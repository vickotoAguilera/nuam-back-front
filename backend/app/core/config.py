"""Configuración de infraestructura del backend."""

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    """Configuración cargada desde variables de entorno."""

    database_url: str | None
    database_echo: bool


def get_settings() -> Settings:
    """Obtiene la configuración sin exigir conexión durante la importación."""
    return Settings(
        database_url=os.getenv("DATABASE_URL"),
        database_echo=os.getenv("DATABASE_ECHO", "false").strip().lower() in {"1", "true", "yes"},
    )
