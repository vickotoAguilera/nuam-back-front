from unittest.mock import MagicMock

from app.models import Base
from app.repositories import (
    CalificacionRepositorio,
    CorredoraRepositorio,
    EventoCapitalRepositorio,
    FactoresRepositorio,
    InstrumentoRepositorio,
    LoteCargaRepositorio,
    RolRepositorio,
    TrazabilidadRepositorio,
    UsuarioRepositorio,
)


def test_modelos_registran_las_nueve_tablas_del_ddl():
    assert set(Base.metadata.tables) == {
        "core.corredoras",
        "core.roles",
        "core.usuarios",
        "core.instrumentos",
        "tributario.eventos_capital",
        "tributario.calificaciones_cabecera",
        "tributario.factores_mensuales",
        "auditoria.lotes_carga",
        "auditoria.trazabilidad",
    }


def test_modelo_factores_contiene_los_treinta_factores():
    tabla = Base.metadata.tables["tributario.factores_mensuales"]
    factores = {columna.name for columna in tabla.columns if columna.name.startswith("factor_")}
    assert factores == {f"factor_{numero:02d}" for numero in range(8, 38)}
    assert not any(constraint.__class__.__name__ == "UniqueConstraint" and "calificacion_id" in {c.name for c in constraint.columns} for constraint in tabla.constraints)


def test_repositorios_se_instancian_con_la_sesion_compartida():
    session = MagicMock()
    repositorios = [
        CorredoraRepositorio(session),
        InstrumentoRepositorio(session),
        RolRepositorio(session),
        UsuarioRepositorio(session),
        EventoCapitalRepositorio(session),
        CalificacionRepositorio(session),
        FactoresRepositorio(session),
        LoteCargaRepositorio(session),
        TrazabilidadRepositorio(session),
    ]
    assert len(repositorios) == 9
    assert all(repositorio.session is session for repositorio in repositorios)


def test_repositorio_factores_restringe_campos_al_rango_08_37():
    assert len(FactoresRepositorio.CAMPOS_FACTORES) == 30
    assert "factor_08" in FactoresRepositorio.CAMPOS_FACTORES
    assert "factor_37" in FactoresRepositorio.CAMPOS_FACTORES
    assert "factor_07" not in FactoresRepositorio.CAMPOS_FACTORES
    assert "factor_38" not in FactoresRepositorio.CAMPOS_FACTORES
