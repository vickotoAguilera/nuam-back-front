
"""Prueba de rollback transaccional contra PostgreSQL real.

Requiere TEST_DATABASE_URL explícita.
Todas las escrituras se ejecutan dentro de una transacción externa
que se revierte al finalizar.
"""

import os
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.models.core import Corredora, Instrumento, Rol, Usuario
from app.models.tributario import (
    CalificacionCabecera,
    EventoCapital,
    FactoresMensuales,
)
from app.models.auditoria import Trazabilidad
from app.repositories.trazabilidad import TrazabilidadRepositorio
from app.schemas.calculos import FactoresCreate
from app.schemas.calificaciones import CalificacionManualCreate
from app.services.calificaciones import CalificacionesService


def _normalizar_url(url: str) -> str:
    """Fuerza psycopg 3 para mantener el mismo driver del proyecto."""
    if url.startswith("postgresql://"):
        return url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1,
        )

    if url.startswith("postgres://"):
        return url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1,
        )

    return url


def test_rollback_real_en_postgresql_ante_fallo_de_auditoria(
    monkeypatch,
):
    """No deben persistir cabecera, factores ni auditorías si falla la operación."""

    database_url = os.getenv("TEST_DATABASE_URL")

    if not database_url:
        pytest.skip(
            "Configura TEST_DATABASE_URL para ejecutar la prueba "
            "de integración contra PostgreSQL."
        )

    url = _normalizar_url(database_url)
    parsed_url = make_url(url)

    # Evita ejecutar accidentalmente esta prueba contra un servidor remoto.
    if parsed_url.host not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail(
            "La prueba transaccional sólo está habilitada para PostgreSQL local."
        )

    engine = create_engine(
        url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )

    connection = None
    transaccion_externa = None
    session_preparacion = None
    session_servicio = None

    try:
        connection = engine.connect()
        transaccion_externa = connection.begin()

        # Obtener un instrumento activo existente.
        instrumento_id = connection.scalar(
            select(Instrumento.id)
            .where(Instrumento.activo.is_(True))
            .order_by(Instrumento.id)
            .limit(1)
        )

        if instrumento_id is None:
            pytest.fail(
                "No existe un instrumento activo para realizar la prueba."
            )

        # Obtener una relación válida entre usuario y corredora.
        usuario_fila = connection.execute(
            select(
                Usuario.id,
                Usuario.corredora_id,
            )
            .join(
                Corredora,
                Corredora.id == Usuario.corredora_id,
            )
            .join(
                Rol,
                Rol.id == Usuario.rol_id,
            )
            .where(
                Usuario.activo.is_(True),
                Corredora.activo.is_(True),
                Rol.activo.is_(True),
            )
            .order_by(Usuario.creado_el)
            .limit(1)
        ).one_or_none()

        if usuario_fila is None:
            pytest.fail(
                "No existe un usuario activo asociado a una corredora y rol activos."
            )

        usuario_id = usuario_fila.id
        corredora_id = usuario_fila.corredora_id

        # Crear un evento temporal dentro de la transacción externa.
        evento_id = uuid4()
        secuencia_evento = uuid4().int % 1_500_000_000 + 1

        session_preparacion = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
            expire_on_commit=False,
        )

        evento = EventoCapital(
            id=evento_id,
            instrumento_id=instrumento_id,
            ejercicio_tributario=2099,
            secuencia_evento=secuencia_evento,
            numero_dividendo=1,
            fecha_pago=date(2099, 12, 31),
            descripcion_evento="Prueba de rollback transaccional",
            valor_historico=Decimal("100.0000"),
        )

        session_preparacion.add(evento)
        session_preparacion.flush()
        session_preparacion.commit()
        session_preparacion.close()
        session_preparacion = None

        # Preparar una nueva sesión protegida por otro savepoint.
        session_servicio = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
            expire_on_commit=False,
        )

        # Conservar el método real: las dos trazas se insertarán y
        # se forzará el error después de insertar la segunda.
        registrar_original = TrazabilidadRepositorio.registrar
        registros_auditados = []

        def registrar_y_fallar_en_segunda(
            repositorio,
            **kwargs,
        ):
            resultado = registrar_original(
                repositorio,
                **kwargs,
            )

            registros_auditados.append(kwargs["registro_id"])

            if len(registros_auditados) == 2:
                raise RuntimeError(
                    "Fallo simulado después de insertar "
                    "la segunda traza de auditoría."
                )

            return resultado

        monkeypatch.setattr(
            TrazabilidadRepositorio,
            "registrar",
            registrar_y_fallar_en_segunda,
        )

        servicio = CalificacionesService(session_servicio)

        datos = CalificacionManualCreate(
            evento_id=evento_id,
            tipo_certificado="CERT_70",
            factores=FactoresCreate(
                factor_08=Decimal("0.60000000"),
                factor_09=Decimal("0.40000000"),
            ),
        )

        # La segunda auditoría falla después de que ambas inserciones
        # fueron ejecutadas y sincronizadas con PostgreSQL.
        with pytest.raises(
            RuntimeError,
            match="Fallo simulado después de insertar",
        ):
            servicio.crear_manual(
                datos=datos,
                corredora_id=corredora_id,
                usuario_id=usuario_id,
                direccion_ip="127.0.0.1",
                user_agent="pytest-postgresql-rollback",
            )

        session_servicio.close()
        session_servicio = None

        # La transacción externa debe continuar activa.
        assert transaccion_externa.is_active

        # El evento temporal sigue visible dentro de la transacción externa.
        eventos_temporales = connection.scalar(
            select(func.count())
            .select_from(EventoCapital)
            .where(EventoCapital.id == evento_id)
        )

        assert eventos_temporales == 1

        # No debe persistir la cabecera.
        cabeceras = connection.scalar(
            select(func.count())
            .select_from(CalificacionCabecera)
            .where(
                CalificacionCabecera.evento_id == evento_id,
                CalificacionCabecera.corredora_id == corredora_id,
            )
        )

        # No deben persistir los factores.
        registros_factores = connection.scalar(
            select(func.count())
            .select_from(FactoresMensuales)
            .where(
                FactoresMensuales.calificacion_id == registros_auditados[0]
            )
        )

        # Tampoco deben persistir las dos trazas insertadas.
        registros_auditoria = connection.scalar(
            select(func.count())
            .select_from(Trazabilidad)
            .where(
                Trazabilidad.registro_id.in_(registros_auditados)
            )
        )

        assert len(registros_auditados) == 2
        assert cabeceras == 0
        assert registros_factores == 0
        assert registros_auditoria == 0

    finally:
        if session_preparacion is not None:
            session_preparacion.close()

        if session_servicio is not None:
            session_servicio.close()

        # Revierte también el evento temporal de preparación.
        if transaccion_externa is not None and transaccion_externa.is_active:
            transaccion_externa.rollback()

        if connection is not None:
            connection.close()

        engine.dispose()
