
from datetime import datetime
from ipaddress import ip_address
from typing import Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


OperacionAuditoria = Literal[
    "INSERT",
    "UPDATE",
    "DELETE",
]


class SchemaBase(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# VALIDACIONES COMUNES
# ---------------------------------------------------------

def validar_fecha_con_zona_horaria(
    value: datetime | None,
) -> datetime | None:
    if value is not None:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "La fecha debe incluir información de zona horaria."
            )

    return value


def validar_direccion_ip(value: str) -> str:
    try:
        return str(ip_address(value))
    except ValueError:
        raise ValueError(
            "La dirección IP proporcionada no es válida."
        ) from None


# ---------------------------------------------------------
# FILTROS DE CONSULTA
# ---------------------------------------------------------

class AuditoriaFiltros(SchemaBase):
    """
    Filtros para consultar la trazabilidad.

    La corredora no se recibe desde el frontend:
    se obtiene del contexto de autenticación para
    impedir consultas sobre otras corredoras.
    """

    fecha_desde: datetime | None = None
    fecha_hasta: datetime | None = None

    usuario_id: UUID | None = None
    registro_id: UUID | None = None

    tabla_afectada: str | None = Field(
        default=None,
        min_length=1,
        max_length=60,
    )

    operacion: OperacionAuditoria | None = None

    limit: int = Field(
        default=25,
        ge=1,
        le=100,
    )

    offset: int = Field(
        default=0,
        ge=0,
    )

    @field_validator("fecha_desde", "fecha_hasta")
    @classmethod
    def validar_fechas(cls, value):
        return validar_fecha_con_zona_horaria(value)

    @field_validator("tabla_afectada")
    @classmethod
    def normalizar_tabla(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError(
                "El nombre de la tabla no puede estar vacío."
            )

        return value

    @model_validator(mode="after")
    def validar_rango_fechas(self):
        if (
            self.fecha_desde is not None
            and self.fecha_hasta is not None
            and self.fecha_desde > self.fecha_hasta
        ):
            raise ValueError(
                "La fecha inicial no puede ser posterior "
                "a la fecha final."
            )

        return self


# ---------------------------------------------------------
# RESPUESTA DE TRAZABILIDAD
# ---------------------------------------------------------

class AuditoriaResponse(SchemaBase):
    """
    Representación de auditoria.trazabilidad.

    Los snapshots JSONB representan los valores anteriores
    y posteriores al cambio.
    """

    id: int = Field(gt=0)

    corredora_id: UUID
    usuario_id: UUID | None = None

    tabla_afectada: str = Field(
        min_length=1,
        max_length=60,
    )

    registro_id: UUID

    operacion: OperacionAuditoria

    valor_anterior: dict[str, Any] | None = None
    valor_nuevo: dict[str, Any] | None = None

    direccion_ip: str = Field(
        min_length=1,
        max_length=45,
    )

    user_agent: str | None = None

    fecha_evento: datetime

    @field_validator("direccion_ip")
    @classmethod
    def validar_ip(cls, value: str) -> str:
        return validar_direccion_ip(value)

    @field_validator("fecha_evento")
    @classmethod
    def validar_fecha(cls, value: datetime) -> datetime:
        return validar_fecha_con_zona_horaria(value)

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# RESPUESTA PAGINADA
# ---------------------------------------------------------

class AuditoriaListadoResponse(SchemaBase):
    items: list[AuditoriaResponse]

    total: int = Field(ge=0)

    limit: int = Field(
        ge=1,
        le=100,
    )

    offset: int = Field(ge=0)
