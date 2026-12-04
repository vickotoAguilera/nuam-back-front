"""Primitivas criptográficas para autenticación y MFA.

- Contraseñas: Argon2id.
- Tokens: JWT HS256 con emisor, audiencia, expiración y propósito.
- Secretos TOTP: AES-256-GCM en reposo.
- MFA: TOTP compatible con RFC 6238 (SHA-1, 6 dígitos, periodo de 30 s).
"""

import base64
import hashlib
import hmac
import secrets
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlencode
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings


class ErrorConfiguracionSeguridad(RuntimeError):
    """Indica que falta o es inválida una clave criptográfica del entorno."""


_PASSWORD_HASHER = PasswordHasher()
# Hash ficticio para que un correo inexistente también consuma una verificación Argon2.
_HASH_PASSWORD_FICTICIO = _PASSWORD_HASHER.hash("nuam-dummy-password-not-for-authentication")
_AAD_TOTP = b"nuam:core.usuarios:mfa_secreto:v2"


def hash_password(password: str) -> str:
    """Genera un hash Argon2id; nunca debe almacenarse la contraseña original."""
    if not isinstance(password, str) or not password:
        raise ValueError("La contraseña no puede estar vacía.")
    return _PASSWORD_HASHER.hash(password)


def verificar_password(password: str, password_hash: str | None) -> bool:
    """Verifica una contraseña sin revelar si el usuario existe."""
    hash_objetivo = password_hash or _HASH_PASSWORD_FICTICIO
    try:
        return _PASSWORD_HASHER.verify(hash_objetivo, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, TypeError):
        return False


def necesita_rehash(password_hash: str) -> bool:
    """Indica si el hash debe actualizarse con los parámetros Argon2 actuales."""
    try:
        return _PASSWORD_HASHER.check_needs_rehash(password_hash)
    except (InvalidHashError, TypeError):
        return False


def _obtener_clave_jwt() -> str:
    clave = get_settings().jwt_secret_key
    if not clave or len(clave.encode("utf-8")) < 32:
        raise ErrorConfiguracionSeguridad(
            "JWT_SECRET_KEY debe configurarse con al menos 32 bytes aleatorios."
        )
    return clave


def crear_token(usuario_id: UUID, *, uso: str) -> tuple[str, int]:
    """Emite un token de acceso o un desafío MFA de corta duración."""
    settings = get_settings()
    if uso == "access":
        duracion = settings.access_token_expire_minutes * 60
    elif uso == "mfa":
        duracion = settings.mfa_token_expire_minutes * 60
    else:
        raise ValueError("El propósito del token no está permitido.")

    ahora = datetime.now(timezone.utc)
    expiracion = ahora + timedelta(seconds=duracion)
    claims = {
        "sub": str(usuario_id),
        "token_use": uso,
        "iat": ahora,
        "exp": expiracion,
        "jti": secrets.token_urlsafe(18),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    token = jwt.encode(claims, _obtener_clave_jwt(), algorithm="HS256")
    return token, duracion


def decodificar_token(token: str, *, uso_esperado: str) -> dict:
    """Valida firma, algoritmo, issuer, audience, expiración y propósito."""
    settings = get_settings()
    claims = jwt.decode(
        token,
        _obtener_clave_jwt(),
        algorithms=["HS256"],
        issuer=settings.jwt_issuer,
        audience=settings.jwt_audience,
        options={"require": ["sub", "token_use", "iat", "exp", "jti", "iss", "aud"]},
    )
    if claims.get("token_use") != uso_esperado:
        raise jwt.InvalidTokenError("El propósito del token no es válido.")
    # Rechaza subject malformado antes de que llegue a la consulta de datos.
    UUID(claims["sub"])
    return claims


def _obtener_clave_cifrado() -> bytes:
    valor = get_settings().totp_encryption_key
    if not valor:
        raise ErrorConfiguracionSeguridad("TOTP_ENCRYPTION_KEY no está configurada.")
    try:
        clave = base64.urlsafe_b64decode(valor + "=" * (-len(valor) % 4))
    except Exception as exc:
        raise ErrorConfiguracionSeguridad("TOTP_ENCRYPTION_KEY no es Base64 URL válido.") from exc
    if len(clave) != 32:
        raise ErrorConfiguracionSeguridad("TOTP_ENCRYPTION_KEY debe representar exactamente 32 bytes.")
    return clave


def cifrar_estado_totp(
    secreto: str,
    *,
    ultimo_contador: int = -1,
    ultimo_iat_mfa: int = 0,
) -> str:
    """Cifra el secreto TOTP y los marcadores anti-repetición en una sola columna.

    El formato binario se mantiene compacto para respetar VARCHAR(100):
    20 bytes de secreto + 8 de contador TOTP + 8 de iat MFA; AES-GCM añade
    nonce y etiqueta de autenticación.
    """
    try:
        secreto_bytes = base64.b32decode(secreto + "=" * (-len(secreto) % 8), casefold=True)
    except (ValueError, TypeError) as exc:
        raise ValueError("El secreto TOTP no tiene un formato Base32 válido.") from exc
    if len(secreto_bytes) != 20:
        raise ValueError("El secreto TOTP debe representar exactamente 160 bits.")
    if ultimo_contador < -1 or ultimo_iat_mfa < 0:
        raise ValueError("Los marcadores anti-repetición no pueden ser negativos.")

    plano = (
        secreto_bytes
        + ultimo_contador.to_bytes(8, byteorder="big", signed=True)
        + ultimo_iat_mfa.to_bytes(8, byteorder="big", signed=False)
    )
    nonce = secrets.token_bytes(12)
    cifrado = AESGCM(_obtener_clave_cifrado()).encrypt(nonce, plano, _AAD_TOTP)
    valor = base64.urlsafe_b64encode(nonce + cifrado).decode("ascii").rstrip("=")
    resultado = f"v2.{valor}"
    if len(resultado) > 100:
        raise ErrorConfiguracionSeguridad(
            "El estado MFA cifrado supera la capacidad de core.usuarios.mfa_secreto."
        )
    return resultado


def descifrar_estado_totp(valor: str) -> tuple[str, int, int]:
    """Descifra secreto, último contador TOTP y último iat MFA consumido."""
    if not valor.startswith("v2."):
        raise ErrorConfiguracionSeguridad(
            "El secreto MFA almacenado no utiliza el formato cifrado esperado."
        )
    try:
        contenido = valor[3:]
        datos = base64.urlsafe_b64decode(contenido + "=" * (-len(contenido) % 4))
        if len(datos) != 64:
            raise ValueError("Contenido cifrado de longitud inesperada.")
        plano = AESGCM(_obtener_clave_cifrado()).decrypt(datos[:12], datos[12:], _AAD_TOTP)
        if len(plano) != 36:
            raise ValueError("Estado MFA descifrado de longitud inesperada.")
        secreto_bytes = plano[:20]
        ultimo_contador = int.from_bytes(plano[20:28], byteorder="big", signed=True)
        ultimo_iat_mfa = int.from_bytes(plano[28:36], byteorder="big", signed=False)
        secreto = base64.b32encode(secreto_bytes).decode("ascii").rstrip("=")
        return secreto, ultimo_contador, ultimo_iat_mfa
    except (InvalidTag, ValueError, UnicodeDecodeError) as exc:
        raise ErrorConfiguracionSeguridad(
            "No fue posible descifrar el estado MFA; revise la clave de cifrado."
        ) from exc

def generar_secreto_totp() -> str:
    """Genera un secreto aleatorio de 160 bits representado en Base32."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _codigo_totp(secreto: str, contador: int) -> str:
    clave = base64.b32decode(secreto + "=" * (-len(secreto) % 8), casefold=True)
    mensaje = contador.to_bytes(8, byteorder="big")
    digest = hmac.new(clave, mensaje, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    numero = int.from_bytes(digest[offset : offset + 4], byteorder="big") & 0x7FFFFFFF
    return f"{numero % 1_000_000:06d}"


def obtener_contador_totp_valido(
    secreto: str,
    codigo: str,
    *,
    instante: int | None = None,
) -> int | None:
    """Devuelve el contador TOTP coincidente en una ventana de ±30 segundos."""
    if len(codigo) != 6 or not codigo.isdigit():
        return None
    contador = int((time.time() if instante is None else instante) // 30)
    try:
        for desplazamiento in (-1, 0, 1):
            candidato = contador + desplazamiento
            if hmac.compare_digest(_codigo_totp(secreto, candidato), codigo):
                return candidato
    except (ValueError, TypeError):
        return None
    return None


def verificar_codigo_totp(secreto: str, codigo: str, *, instante: int | None = None) -> bool:
    """Verifica TOTP RFC 6238; la prevención de repetición la aplica el servicio."""
    return obtener_contador_totp_valido(secreto, codigo, instante=instante) is not None

def generar_uri_totp(secreto: str, *, correo: str) -> str:
    """Genera la URI otpauth para Google Authenticator, Microsoft Authenticator, etc."""
    issuer = get_settings().mfa_issuer
    etiqueta = quote(f"{issuer}:{correo}", safe="")
    parametros = urlencode(
        {
            "secret": secreto,
            "issuer": issuer,
            "algorithm": "SHA1",
            "digits": 6,
            "period": 30,
        }
    )
    return f"otpauth://totp/{etiqueta}?{parametros}"


def obtener_hash_ficticio() -> str:
    """Hash usado en el flujo de autenticación para correos inexistentes."""
    return _HASH_PASSWORD_FICTICIO
