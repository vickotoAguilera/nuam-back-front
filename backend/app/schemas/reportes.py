
from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


OrigenDatos = Literal[
    "CARGA_MASIVA_CSV",
    "INGRESO_MANUAL",
    "API_REST",
]

FormatoExportacion = Literal[
    "CSV",
    "XLSX",
]


class SchemaBase(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# FILTROS DE REPORTES
# ---------------------------------------------------------

class ReporteFiltros(SchemaBase):
    """
    Parámetros para consultar información tributaria.

    La corredora se obtiene del contexto de autenticación.
    No se permite seleccionar otra corredora desde el frontend.
    """

    mercado: str | None = Field(
        default=None,
        min_length=1,
        max_length=10,
    )

    origen_datos: OrigenDatos | None = None

    ejercicio_tributario: int | None = Field(
        default=None,
        ge=2000,
        le=2100,
    )

    @field_validator("mercado")
    @classmethod
    def normalizar_mercado(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip().upper()

        if not value:
            raise ValueError(
                "El mercado no puede estar vacío."
            )

        return value


# ---------------------------------------------------------
# SOLICITUD DE EXPORTACIÓN
# ---------------------------------------------------------

class ReporteExportacionRequest(SchemaBase):
    """
    Parámetros para generar una exportación de información
    tributaria según los filtros seleccionados.
    """

    filtros: ReporteFiltros = Field(
        default_factory=ReporteFiltros,
    )

    formato: FormatoExportacion


# ---------------------------------------------------------
# METADATOS DE EXPORTACIÓN
# ---------------------------------------------------------

class ReporteExportacionResponse(SchemaBase):
    """
    Metadatos de un archivo generado.

    No contiene el archivo binario. La descarga se realizará
    mediante una respuesta HTTP de tipo StreamingResponse
    o FileResponse, según la estrategia de generación.
    """

    nombre_archivo: str = Field(
        min_length=1,
        max_length=150,
    )

    formato: FormatoExportacion

    total_registros: int = Field(ge=0)

    generado_el: datetime

    @field_validator("generado_el")
    @classmethod
    def validar_fecha(
        cls,
        value: datetime,
    ) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "La fecha debe incluir información de zona horaria."
            )

        return value
