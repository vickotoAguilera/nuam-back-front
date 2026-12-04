"""Pruebas unitarias de aislamiento de consultas del mantenedor."""

from uuid import uuid4
from unittest.mock import MagicMock

from sqlalchemy.dialects import postgresql

from app.models.tributario import CalificacionCabecera
from app.repositories.calificaciones_consulta import CalificacionesConsultaRepositorio


def test_consulta_base_restringe_por_corredora():
    corredora_id = uuid4()
    consulta = CalificacionesConsultaRepositorio._consulta_base(
        corredora_id=corredora_id,
        mercado="ACN",
        origen_datos="INGRESO_MANUAL",
        ejercicio_tributario=2026,
    )
    compilada = consulta.compile(dialect=postgresql.dialect())

    assert "tributario.calificaciones_cabecera.corredora_id" in str(compilada)
    assert corredora_id in compilada.params.values()
    assert "core.instrumentos.mercado" in str(compilada)
    assert "tributario.calificaciones_cabecera.origen_datos" in str(compilada)
    assert "tributario.eventos_capital.ejercicio_tributario" in str(compilada)


def test_consulta_detalle_incluye_id_y_corredora():
    corredora_id = uuid4()
    calificacion_id = uuid4()
    consulta = CalificacionesConsultaRepositorio._consulta_base(
        corredora_id=corredora_id
    ).where(CalificacionCabecera.id == calificacion_id)
    compilada = consulta.compile(dialect=postgresql.dialect())

    assert corredora_id in compilada.params.values()
    assert calificacion_id in compilada.params.values()


def test_listar_factores_vacio_no_consulta_base_datos():
    session = MagicMock()
    repositorio = CalificacionesConsultaRepositorio(session)

    resultado = repositorio.listar_factores(calificacion_ids=[])

    assert resultado == {}
    session.scalars.assert_not_called()
