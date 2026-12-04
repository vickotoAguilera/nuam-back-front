
"""Pruebas del endpoint de creación manual de calificaciones."""

from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies.auth import get_current_user
from app.core.database import get_db
from app.main import app
from app.services.autenticacion import UsuarioContexto
from app.services.calificaciones import (
    CalificacionDuplicadaError,
    ContextoAuditoriaIncompletoError,
    EventoNoEncontradoError,
    InstrumentoInactivoError,
)


CORREDORA_ID = uuid4()
USUARIO_ID = uuid4()
EVENTO_ID = uuid4()
CALIFICACION_ID = uuid4()
FACTOR_ID = uuid4()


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
    return UsuarioContexto(
        usuario=usuario,
        rol_nombre="ADMINISTRADOR",
    )


@pytest.fixture
def cliente_autenticado():
    session = MagicMock()

    def db_falsa():
        yield session

    app.dependency_overrides[get_db] = db_falsa
    app.dependency_overrides[get_current_user] = _contexto

    try:
        with TestClient(app) as cliente:
            yield cliente, session
    finally:
        app.dependency_overrides.clear()


def _payload() -> dict:
    return {
        "evento_id": str(EVENTO_ID),
        "tipo_certificado": "CERT_70",
        "factores": {
            "factor_08": "0.60000000",
            "factor_09": "0.40000000",
        },
    }


def _resultado_calificacion():
    ahora = datetime.now(timezone.utc)

    calificacion = SimpleNamespace(
        id=CALIFICACION_ID,
        tipo_certificado="CERT_70",
        origen_datos="INGRESO_MANUAL",
        estado="ACTIVA",
        creado_el=ahora,
        actualizado_el=ahora,
    )

    instrumento = SimpleNamespace(
        nemo="NUAM-DEMO-01",
        razon_social_emisor="Empresa de prueba",
        mercado="ACN",
    )

    evento = SimpleNamespace(
        ejercicio_tributario=2026,
        secuencia_evento=1,
        numero_dividendo=1,
        fecha_pago=date(2026, 5, 15),
        descripcion_evento="Evento de prueba",
        valor_historico=Decimal("125.5000"),
    )

    valores_factores = {
        f"factor_{numero:02d}": Decimal("0")
        for numero in range(8, 38)
    }
    valores_factores["factor_08"] = Decimal("0.60000000")
    valores_factores["factor_09"] = Decimal("0.40000000")

    factores = SimpleNamespace(
        id=FACTOR_ID,
        calificacion_id=CALIFICACION_ID,
        creado_el=ahora,
        **valores_factores,
    )

    return calificacion, evento, instrumento, factores


def test_crear_calificacion_manual_devuelve_201(
    cliente_autenticado,
):
    cliente, session = cliente_autenticado
    resultado = _resultado_calificacion()

    with patch(
        "app.api.routes.calificaciones.CalificacionesService"
    ) as servicio_mock:
        servicio_mock.return_value.crear_manual.return_value = resultado

        respuesta = cliente.post(
            "/api/v1/calificaciones/",
            json=_payload(),
            headers={"user-agent": "nuam-tests"},
        )

    assert respuesta.status_code == 201

    cuerpo = respuesta.json()

    assert cuerpo["id"] == str(CALIFICACION_ID)
    assert cuerpo["tipo_certificado"] == "CERT_70"
    assert cuerpo["origen_datos"] == "INGRESO_MANUAL"
    assert cuerpo["estado"] == "ACTIVA"
    assert len(cuerpo["factores"]) == 1

    servicio_mock.assert_called_once_with(session)

    llamada = servicio_mock.return_value.crear_manual.call_args

    assert llamada.kwargs["corredora_id"] == CORREDORA_ID
    assert llamada.kwargs["usuario_id"] == USUARIO_ID
    assert llamada.kwargs["direccion_ip"] is not None
    assert llamada.kwargs["user_agent"] == "nuam-tests"


@pytest.mark.parametrize(
    ("excepcion", "codigo_http"),
    [
        (EventoNoEncontradoError, 404),
        (InstrumentoInactivoError, 409),
        (CalificacionDuplicadaError, 409),
        (ContextoAuditoriaIncompletoError, 503),
        (SQLAlchemyError, 503),
    ],
)
def test_crear_calificacion_manual_traduce_errores(
    cliente_autenticado,
    excepcion,
    codigo_http,
):
    cliente, _ = cliente_autenticado

    with patch(
        "app.api.routes.calificaciones.CalificacionesService"
    ) as servicio_mock:
        servicio_mock.return_value.crear_manual.side_effect = excepcion(
            "Error controlado de prueba"
        )

        respuesta = cliente.post(
            "/api/v1/calificaciones/",
            json=_payload(),
        )

    assert respuesta.status_code == codigo_http


def test_no_permite_enviar_corredora_desde_el_cliente(
    cliente_autenticado,
):
    cliente, _ = cliente_autenticado

    payload = _payload()
    payload["corredora_id"] = str(uuid4())

    with patch(
        "app.api.routes.calificaciones.CalificacionesService"
    ) as servicio_mock:
        respuesta = cliente.post(
            "/api/v1/calificaciones/",
            json=payload,
        )

    assert respuesta.status_code == 422
    servicio_mock.assert_not_called()
