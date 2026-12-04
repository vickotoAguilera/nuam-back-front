"""Pruebas de autenticación obligatoria en los módulos de negocio."""

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_current_corredora_id, get_current_user
from app.core.database import get_db
from app.main import app
from app.services.autenticacion import UsuarioContexto


CORREDORA_ID = UUID("04b99e6a-8624-42b9-b76e-33139c0285de")
USUARIO_ID = UUID("3d7ede97-45d7-447c-b0da-c7135065b146")


def _contexto() -> UsuarioContexto:
    usuario = SimpleNamespace(
        id=USUARIO_ID,
        corredora_id=CORREDORA_ID,
        rol_id=1,
        nombre_completo="Usuario de prueba",
        correo="usuario@example.test",
        activo=True,
        mfa_habilitado=False,
    )
    return UsuarioContexto(usuario=usuario, rol_nombre="ADMINISTRADOR")


@pytest.fixture
def cliente_sin_autenticacion():
    def db_falsa():
        yield object()

    app.dependency_overrides[get_db] = db_falsa
    app.dependency_overrides.pop(get_current_user, None)
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


@pytest.fixture
def cliente_autenticado():
    app.dependency_overrides[get_current_user] = _contexto
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("get", "/api/v1/calificaciones/"),
        ("post", "/api/v1/calculos/factores"),
        ("post", "/api/v1/cargas-masivas/"),
        ("get", "/api/v1/usuarios/"),
        ("get", "/api/v1/auditoria/"),
        ("get", "/api/v1/reportes/calificaciones"),
    ],
)
def test_modulos_de_negocio_requieren_autenticacion(
    cliente_sin_autenticacion: TestClient,
    metodo: str,
    ruta: str,
):
    respuesta = getattr(cliente_sin_autenticacion, metodo)(ruta)
    assert respuesta.status_code == 401


def test_modulo_de_negocio_permite_usuario_autenticado(
    cliente_autenticado: TestClient,
):
    respuesta = cliente_autenticado.get("/api/v1/calificaciones/")
    assert respuesta.status_code == 200


def test_tenant_se_obtiene_desde_identidad_autenticada():
    contexto = _contexto()
    assert get_current_corredora_id(contexto) == CORREDORA_ID


def test_repositorio_factores_filtra_por_corredora():
    from unittest.mock import MagicMock

    from sqlalchemy.dialects import postgresql

    from app.repositories.factores import FactoresRepositorio

    session = MagicMock()
    session.scalars.return_value.first.return_value = None
    repositorio = FactoresRepositorio(session)

    repositorio.obtener_por_id_y_calificacion(
        uuid4(),
        uuid4(),
        CORREDORA_ID,
    )

    consulta = session.scalars.call_args.args[0]
    sql = str(consulta.compile(dialect=postgresql.dialect()))
    assert "JOIN tributario.calificaciones_cabecera" in sql
    assert "tributario.calificaciones_cabecera.corredora_id" in sql
    assert CORREDORA_ID in consulta.compile(dialect=postgresql.dialect()).params.values()


def test_repositorio_factores_no_crea_para_calificacion_ajena():
    from unittest.mock import MagicMock

    from app.repositories.factores import FactoresRepositorio

    session = MagicMock()
    session.scalars.return_value.first.return_value = None
    repositorio = FactoresRepositorio(session)

    with pytest.raises(LookupError, match="no existe o no pertenece"):
        repositorio.crear(
            calificacion_id=uuid4(),
            corredora_id=CORREDORA_ID,
            valores={},
        )

    session.add.assert_not_called()
