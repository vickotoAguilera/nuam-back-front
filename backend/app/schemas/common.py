from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SchemaBase(BaseModel):
    """Configuración común para los contratos de la API."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


def validar_fecha_con_zona_horaria(value: datetime | None) -> datetime | None:
    """Valida valores destinados a columnas TIMESTAMPTZ."""
    if value is not None and (value.tzinfo is None or value.utcoffset() is None):
        raise ValueError("La fecha debe incluir información de zona horaria.")
    return value


def normalizar_correo(value):
    """Normaliza correos antes de validarlos y persistirlos."""
    if isinstance(value, str):
        return value.strip().casefold()
    return value
