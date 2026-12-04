"""Carga idempotente de datos de demostración para calificaciones.

No crea ni altera tablas. Requiere una corredora y un usuario ya existentes.
Ejecutar desde backend/: python -m app.scripts.seed_demo_calificaciones
"""

from __future__ import annotations

import argparse
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_session_factory
from app.models.core import Corredora, Instrumento, Usuario
from app.models.tributario import (
    CalificacionCabecera,
    EventoCapital,
    FactoresMensuales,
)

# Identificadores estables para que las ejecuciones repetidas no dupliquen
# el evento, la cabecera ni la fila de factores.
EVENTO_ID = UUID("d1a00000-0000-4000-8000-000000000001")
CALIFICACION_ID = UUID("d1a00000-0000-4000-8000-000000000001")
FACTORES_ID = UUID("d1a00000-0000-4000-8000-000000000001")

NEMO_DEMO = "NUAM-DEMO-01"
EJERCICIO = 2026
SECUENCIA = 1
FECHA_PAGO = __import__("datetime").date(2026, 5, 15)
TIPO_CERTIFICADO = "CERT_70"


def parsear_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Carga un instrumento, evento, calificación y factores de demostración."
    )
    parser.add_argument(
        "--codigo-corredora",
        default="DEMO01",
        help="Código de la corredora previamente creada (por defecto: DEMO01).",
    )
    parser.add_argument(
        "--correo",
        required=True,
        help="Correo del usuario existente que quedará como registrador.",
    )
    return parser.parse_args()


def obtener_o_crear_instrumento(db: Session) -> Instrumento:
    instrumento = db.scalar(
        select(Instrumento).where(Instrumento.nemo == NEMO_DEMO)
    )
    if instrumento is not None:
        return instrumento

    instrumento = Instrumento(
        nemo=NEMO_DEMO,
        razon_social_emisor="Emisor de Demostración SpA",
        rut_emisor="76987654-3",
        mercado="ACN",
        tipo_sociedad="A",
        activo=True,
    )
    db.add(instrumento)
    db.flush()
    return instrumento


def obtener_o_crear_evento(db: Session, instrumento: Instrumento) -> EventoCapital:
    evento = db.scalar(
        select(EventoCapital).where(
            EventoCapital.instrumento_id == instrumento.id,
            EventoCapital.ejercicio_tributario == EJERCICIO,
            EventoCapital.secuencia_evento == SECUENCIA,
            EventoCapital.fecha_pago == FECHA_PAGO,
        )
    )
    if evento is not None:
        return evento

    evento = EventoCapital(
        id=EVENTO_ID,
        instrumento_id=instrumento.id,
        ejercicio_tributario=EJERCICIO,
        secuencia_evento=SECUENCIA,
        numero_dividendo=1,
        fecha_pago=FECHA_PAGO,
        descripcion_evento="Dividendo de demostración para pruebas del mantenedor",
        valor_historico=Decimal("125.5000"),
    )
    db.add(evento)
    db.flush()
    return evento


def obtener_o_crear_calificacion(
    db: Session,
    *,
    corredora: Corredora,
    evento: EventoCapital,
    usuario: Usuario,
) -> CalificacionCabecera:
    calificacion = db.scalar(
        select(CalificacionCabecera).where(
            CalificacionCabecera.corredora_id == corredora.id,
            CalificacionCabecera.evento_id == evento.id,
            CalificacionCabecera.tipo_certificado == TIPO_CERTIFICADO,
        )
    )
    if calificacion is not None:
        return calificacion

    calificacion = CalificacionCabecera(
        id=CALIFICACION_ID,
        corredora_id=corredora.id,
        evento_id=evento.id,
        tipo_certificado=TIPO_CERTIFICADO,
        origen_datos="INGRESO_MANUAL",
        estado="ACTIVA",
        usuario_registro_id=usuario.id,
    )
    db.add(calificacion)
    db.flush()
    return calificacion


def obtener_o_crear_factores(
    db: Session,
    calificacion: CalificacionCabecera,
) -> tuple[FactoresMensuales | None, bool]:
    # El DDL no declara UNIQUE(calificacion_id). Si ya hay una fila,
    # no agregamos otra ni sobrescribimos factores que puedan ser reales.
    existente = db.scalar(
        select(FactoresMensuales)
        .where(FactoresMensuales.calificacion_id == calificacion.id)
        .order_by(FactoresMensuales.creado_el.asc(), FactoresMensuales.id.asc())
    )
    if existente is not None:
        return existente, False

    factores = {
        f"factor_{numero:02d}": Decimal("0.00000000")
        for numero in range(8, 38)
    }
    factores["factor_08"] = Decimal("0.60000000")
    factores["factor_09"] = Decimal("0.40000000")

    entidad = FactoresMensuales(
        id=FACTORES_ID,
        calificacion_id=calificacion.id,
        **factores,
    )
    db.add(entidad)
    db.flush()
    return entidad, True


def ejecutar() -> None:
    args = parsear_argumentos()
    SessionFactory = get_session_factory()

    with SessionFactory() as db:
        with db.begin():
            corredora = db.scalar(
                select(Corredora).where(
                    Corredora.codigo_corredora == args.codigo_corredora
                )
            )
            if corredora is None:
                raise SystemExit(
                    f"No existe la corredora {args.codigo_corredora!r}. "
                    "Crea primero los datos iniciales."
                )
            if not corredora.activo:
                raise SystemExit("La corredora seleccionada está inactiva.")

            usuario = db.scalar(
                select(Usuario).where(Usuario.correo == args.correo.strip().lower())
            )
            if usuario is None:
                raise SystemExit(
                    f"No existe el usuario {args.correo!r}."
                )
            if not usuario.activo:
                raise SystemExit("El usuario registrador está inactivo.")
            if usuario.corredora_id != corredora.id:
                raise SystemExit(
                    "El usuario no pertenece a la corredora indicada. "
                    "No se insertaron datos."
                )

            instrumento = obtener_o_crear_instrumento(db)
            evento = obtener_o_crear_evento(db, instrumento)
            calificacion = obtener_o_crear_calificacion(
                db,
                corredora=corredora,
                evento=evento,
                usuario=usuario,
            )
            factores, factores_creados = obtener_o_crear_factores(
                db,
                calificacion,
            )

            # Copiar valores antes de cerrar la sesión.
            resumen = {
                "corredora": corredora.codigo_corredora,
                "usuario": usuario.correo,
                "instrumento": instrumento.nemo,
                "instrumento_id": instrumento.id,
                "evento_id": evento.id,
                "calificacion_id": calificacion.id,
                "factores_id": factores.id if factores else None,
                "factores_creados": factores_creados,
            }

    print("\nCarga de demostración completada.")
    for clave, valor in resumen.items():
        print(f"{clave}: {valor}")
    if not resumen["factores_creados"]:
        print(
            "Nota: ya existía una fila de factores para esta calificación; "
            "se conservó sin modificaciones."
        )
    print("\nNo se modificó el esquema de PostgreSQL.")


if __name__ == "__main__":
    ejecutar()
