"""Pruebas unitarias de las primitivas de seguridad del módulo de autenticación."""

import base64
import secrets
import time
from uuid import uuid4

import jwt
import pytest

from app.core import security


def configurar_claves(monkeypatch):
    jwt_secret = secrets.token_urlsafe(48)
    encryption_key = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")
    monkeypatch.setenv("JWT_SECRET_KEY", jwt_secret)
    monkeypatch.setenv("TOTP_ENCRYPTION_KEY", encryption_key)


def test_password_argon2id_verifica_sin_guardar_texto_plano():
    password = "Clave-de-prueba-2026!"
    password_hash = security.hash_password(password)

    assert password_hash.startswith("$argon2id$")
    assert security.verificar_password(password, password_hash)
    assert not security.verificar_password("otra-clave", password_hash)
    assert not security.verificar_password(password, None)


def test_jwt_exige_firma_y_proposito_correcto(monkeypatch):
    configurar_claves(monkeypatch)
    usuario_id = uuid4()

    token, duracion = security.crear_token(usuario_id, uso="access")
    claims = security.decodificar_token(token, uso_esperado="access")

    assert claims["sub"] == str(usuario_id)
    assert claims["token_use"] == "access"
    assert duracion == 15 * 60
    with pytest.raises(jwt.InvalidTokenError):
        security.decodificar_token(token, uso_esperado="mfa")


def test_secreto_totp_se_cifra_y_descifra_en_formato_compatible_con_ddl(monkeypatch):
    configurar_claves(monkeypatch)
    secreto = security.generar_secreto_totp()

    cifrado = security.cifrar_estado_totp(
        secreto,
        ultimo_contador=1234,
        ultimo_iat_mfa=5678,
    )

    assert cifrado.startswith("v2.")
    assert len(cifrado) <= 100
    assert cifrado != secreto
    assert security.descifrar_estado_totp(cifrado) == (secreto, 1234, 5678)


def test_totp_verifica_codigo_en_ventana_de_treinta_segundos(monkeypatch):
    configurar_claves(monkeypatch)
    secreto = security.generar_secreto_totp()
    instante = int(time.time())
    contador = instante // 30
    codigo = security._codigo_totp(secreto, contador)

    contador_valido = security.obtener_contador_totp_valido(secreto, codigo, instante=instante)
    assert contador_valido == contador
    assert security.verificar_codigo_totp(secreto, codigo, instante=instante)
    assert not security.verificar_codigo_totp(secreto, "000000", instante=instante)
    assert not security.verificar_codigo_totp(secreto, "12345", instante=instante)
    assert contador_valido > contador - 1


def test_uri_totp_declara_parametros_esperados(monkeypatch):
    configurar_claves(monkeypatch)
    monkeypatch.setenv("MFA_ISSUER", "nuam")
    secreto = security.generar_secreto_totp()

    uri = security.generar_uri_totp(secreto, correo="usuario@ejemplo.cl")

    assert uri.startswith("otpauth://totp/")
    assert "issuer=nuam" in uri
    assert "algorithm=SHA1" in uri
    assert "digits=6" in uri
    assert "period=30" in uri
