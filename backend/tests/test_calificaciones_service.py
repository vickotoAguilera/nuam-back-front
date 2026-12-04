
"""Pruebas de transacciones del servicio de calificaciones."""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models.tributario import (
    CalificacionCabecera,
    FactoresMensuales,
)
from app.repositories.calificacion import CalificacionRepositorio
from app.repositories.evento_capital import EventoCapitalRepositorio
from app.repositories.factores import FactoresRepositorio
from app.repositories.trazabilidad import TrazabilidadRepositorio
from app.schemas.calculos import FactoresCreate
from app.schemas.calificaciones import CalificacionManualCreate
from app.services.calificaciones import CalificacionesService


def test_rollback_si_falla_la_segunda_auditoria(monkeypatch):
    """Un fallo de auditoría debe revertir toda la operación."""

    session = MagicMock()

    corredora_id = uuid4()
    usuario_id = uuid4()
    evento_id = uuid4()
    calificacion_id = uuid4()

    evento = SimpleNamespace(id=evento_id)
    instrumento = SimpleNamespace(activo=True)

    calificacion = SimpleNamespace(
        id=calificacion_id,
        corredora_id=corredora_id,
        evento_id=evento_id,
        tipo_certificado="CERT_44",
        origen_datos="INGRESO_MANUAL",
        estado="ACTIVA",
        usuario_registro_id=usuario_id,
    )

    valores_factores = {
        f"factor_{numero:02d}": Decimal("0")
        for numero in range(8, 38)
    }
    valores_factores["factor_08"] = Decimal("0.6")
    valores_factores["factor_09"] = Decimal("0.4")

    factores = SimpleNamespace(
        id=uuid4(),
        calificacion_id=calificacion_id,
        **valores_factores,
    )

    # Simular las consultas y operaciones de los repositorios.
    monkeypatch.setattr(
        EventoCapitalRepositorio,
        "obtener_con_instrumento",
        lambda self, identificador: (evento, instrumento),
    )

    monkeypatch.setattr(
        CalificacionRepositorio,
        "obtener_por_evento_y_tipo",
        lambda self, **kwargs: None,
    )

    monkeypatch.setattr(
        CalificacionRepositorio,
        "crear",
        lambda self, **kwargs: calificacion,
    )

    monkeypatch.setattr(
        FactoresRepositorio,
        "crear",
        lambda self, **kwargs: factores,
    )

    # La primera auditoría funciona; la segunda falla.
    auditorias_registradas = []

    def registrar_auditoria(self, **kwargs):
        auditorias_registradas.append(kwargs)

        if len(auditorias_registradas) == 2:
            raise RuntimeError("Fallo simulado en la auditoría de factores.")

    monkeypatch.setattr(
        TrazabilidadRepositorio,
        "registrar",
        registrar_auditoria,
    )

    servicio = CalificacionesService(session)

    datos = CalificacionManualCreate(
        evento_id=evento_id,
        tipo_certificado="CERT_44",
        factores=FactoresCreate(
            factor_08=Decimal("0.6"),
            factor_09=Decimal("0.4"),
        ),
    )

    # La operación debe fallar y propagar el error.
    with pytest.raises(
        RuntimeError,
        match="Fallo simulado en la auditoría de factores",
    ):
        servicio.crear_manual(
            datos=datos,
            corredora_id=corredora_id,
            usuario_id=usuario_id,
            direccion_ip="127.0.0.1",
            user_agent="pytest",
        )

    # Verificar el comportamiento transaccional.
    assert len(auditorias_registradas) == 2
    assert session.rollback.call_count == 1
    session.commit.assert_not_called()
