"""Configuración centralizada de infraestructura del backend."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


# Ruta absoluta al directorio backend/.
DIRECTORIO_BACKEND = Path(__file__).resolve().parents[2]
ARCHIVO_ENTORNO = DIRECTORIO_BACKEND / ".env"

# Las variables del sistema operativo tienen prioridad sobre el archivo local.
load_dotenv(dotenv_path=ARCHIVO_ENTORNO, override=False)


def _leer_entero(nombre: str, valor_por_defecto: int, minimo: int = 1) -> int:
    valor = os.getenv(nombre, str(valor_por_defecto)).strip()
    try:
        resultado = int(valor)
    except ValueError as exc:
        raise RuntimeError(f"La variable {nombre} debe ser un número entero.") from exc
    if resultado < minimo:
        raise RuntimeError(f"La variable {nombre} debe ser mayor o igual a {minimo}.")
    return resultado


@dataclass(frozen=True, slots=True)
class Settings:
    """Configuración inmutable de base de datos y seguridad."""

    database_url: str | None
    database_echo: bool
    jwt_secret_key: str | None
    jwt_issuer: str
    jwt_audience: str
    access_token_expire_minutes: int
    mfa_token_expire_minutes: int
    totp_encryption_key: str | None
    mfa_issuer: str


def get_settings() -> Settings:
    """Lee la configuración sin almacenar secretos en el código fuente."""
    database_url = os.getenv("DATABASE_URL")
    database_echo = os.getenv("DATABASE_ECHO", "false")

    jwt_secret_key = os.getenv("JWT_SECRET_KEY")
    totp_encryption_key = os.getenv("TOTP_ENCRYPTION_KEY")

    return Settings(
        database_url=database_url.strip() or None if database_url else None,
        database_echo=database_echo.strip().lower() in {"1", "true", "yes", "on"},
        jwt_secret_key=jwt_secret_key.strip() or None if jwt_secret_key else None,
        jwt_issuer=os.getenv("JWT_ISSUER", "nuam-api").strip(),
        jwt_audience=os.getenv("JWT_AUDIENCE", "nuam-client").strip(),
        access_token_expire_minutes=_leer_entero("ACCESS_TOKEN_EXPIRE_MINUTES", 15),
        mfa_token_expire_minutes=_leer_entero("MFA_TOKEN_EXPIRE_MINUTES", 5),
        totp_encryption_key=totp_encryption_key.strip() or None if totp_encryption_key else None,
        mfa_issuer=os.getenv("MFA_ISSUER", "nuam").strip(),
    )
