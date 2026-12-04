
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from .calculos import FactoresCreate, FactoresResponse

# Valores admitidos por el DDL.
TipoCertificado = Literal["CERT_70", "CERT_44"]

OrigenDatos = Literal[
    "CARGA_MASIVA_CSV",
    "INGRESO_MANUAL",
    "API_REST",
]

EstadoCalificacion = Literal[
    "BORRADOR",
    "ACTIVA",
    "OBSOLETA",
    "ANULADA",
]


def validar_fecha_con_zona_horaria(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(
            "La fecha debe incluir información de zona horaria."
        )

    return value


class SchemaBase(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# CREACIÓN
# ---------------------------------------------------------

class CalificacionCreate(SchemaBase):
    """
    Datos necesarios para crear la cabecera de una calificación.

    La corredora, el usuario y el origen se obtienen
    del contexto del backend, nunca del frontend.
    """

    evento_id: UUID
    tipo_certificado: TipoCertificado



class CalificacionManualCreate(SchemaBase):
    """
    Contrato para registrar manualmente una calificación tributaria.

    Los datos de corredora, usuario, origen y estado son determinados
    exclusivamente por el backend.
    """

    evento_id: UUID
    tipo_certificado: TipoCertificado
    factores: FactoresCreate


# ---------------------------------------------------------
# MODIFICACIÓN DE ESTADO
# ---------------------------------------------------------

class CalificacionEstadoUpdate(SchemaBase):
    """
    Solicitud para modificar el estado de una calificación.

    Las transiciones permitidas se controlan en el servicio.
    """

    estado: EstadoCalificacion


# ---------------------------------------------------------
# FILTROS DEL MANTENEDOR
# ---------------------------------------------------------

class CalificacionFiltros(SchemaBase):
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

    limit: int = Field(
        default=25,
        ge=1,
        le=100,
    )

    offset: int = Field(
        default=0,
        ge=0,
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
# RESPUESTA DE CABECERA
# ---------------------------------------------------------

class CalificacionResponse(SchemaBase):
    """
    Representación de tributario.calificaciones_cabecera.
    """

    id: UUID
    corredora_id: UUID
    evento_id: UUID
    tipo_certificado: TipoCertificado
    origen_datos: OrigenDatos
    estado: EstadoCalificacion
    usuario_registro_id: UUID
    creado_el: datetime
    actualizado_el: datetime

    @field_validator("creado_el", "actualizado_el")
    @classmethod
    def validar_fechas(
        cls,
        value: datetime,
    ) -> datetime:

        return validar_fecha_con_zona_horaria(value)

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# INFORMACIÓN DEL INSTRUMENTO
# ---------------------------------------------------------

class InstrumentoCalificacionResumen(SchemaBase):
    """
    Datos obtenidos mediante la relación con core.instrumentos.
    """

    nemo: str = Field(max_length=40)
    razon_social_emisor: str = Field(max_length=150)
    mercado: str = Field(max_length=10)

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# INFORMACIÓN DEL EVENTO DE CAPITAL
# ---------------------------------------------------------

class EventoCalificacionResumen(SchemaBase):
    """
    Datos obtenidos mediante la relación con
    tributario.eventos_capital.
    """

    ejercicio_tributario: int = Field(
        ge=2000,
        le=2100,
    )

    secuencia_evento: int
    numero_dividendo: int | None = None
    fecha_pago: date

    descripcion_evento: str | None = Field(
        default=None,
        max_length=150,
    )

    valor_historico: Decimal | None = Field(
        default=None,
        max_digits=16,
        decimal_places=4,
    )

    instrumento: InstrumentoCalificacionResumen

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# RESPUESTA PARA LA GRILLA
# ---------------------------------------------------------

class CalificacionListadoResponse(SchemaBase):
    """
    Información de una calificación para el mantenedor.

    Combina cabecera, evento, instrumento y factores.
    """

    id: UUID
    tipo_certificado: TipoCertificado
    origen_datos: OrigenDatos
    estado: EstadoCalificacion

    creado_el: datetime
    actualizado_el: datetime

    evento: EventoCalificacionResumen

    # El DDL actual no impone UNIQUE sobre calificacion_id.
    # Por eso se representa como colección hasta confirmar
    # la cardinalidad definitiva con el responsable de BD.
    factores: list[FactoresResponse] = Field(
        default_factory=list,
    )

    @field_validator("creado_el", "actualizado_el")
    @classmethod
    def validar_fechas(
        cls,
        value: datetime,
    ) -> datetime:

        return validar_fecha_con_zona_horaria(value)

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# RESPUESTA RESUMIDA
# ---------------------------------------------------------

class CalificacionResumenResponse(SchemaBase):
    """
    Respuesta compacta cuando no se necesita el detalle
    del evento, instrumento ni factores.
    """

    id: UUID
    evento_id: UUID
    tipo_certificado: TipoCertificado
    origen_datos: OrigenDatos
    estado: EstadoCalificacion

    creado_el: datetime
    actualizado_el: datetime

    @field_validator("creado_el", "actualizado_el")
    @classmethod
    def validar_fechas(
        cls,
        value: datetime,
    ) -> datetime:

        return validar_fecha_con_zona_horaria(value)

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# RESPUESTA PAGINADA
# ---------------------------------------------------------

class CalificacionPaginadaResponse(SchemaBase):
    items: list[CalificacionListadoResponse]

    total: int = Field(ge=0)

    limit: int = Field(
        ge=1,
        le=100,
    )

    offset: int = Field(ge=0)
