
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


# Límites de presentación.
MAX_FILAS_PREVISUALIZACION = 20
MAX_ERRORES_PREVISUALIZACION = 100


# Valores permitidos por el sistema.
TipoCarga = Literal["MONTOS", "FACTORES"]

TipoCertificado = Literal["CERT_70", "CERT_44"]

EstadoCarga = Literal[
    "EN_PROCESO",
    "EXITOSA",
    "CON_ERRORES",
    "FALLIDA",
]


# Configuración común de los schemas.
class SchemaBase(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


# Validación reutilizable del nombre del archivo.
def validar_nombre_archivo_csv(value: str) -> str:
    if "/" in value or "\\" in value:
        raise ValueError(
            "El nombre del archivo no debe contener rutas."
        )

    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ValueError(
            "El nombre del archivo contiene caracteres no permitidos."
        )

    if not value.lower().endswith(".csv"):
        raise ValueError(
            "El archivo debe tener extensión .csv."
        )

    return value


# Validación reutilizable de fechas TIMESTAMPTZ.
def validar_fecha_con_zona_horaria(
    value: datetime | None,
) -> datetime | None:
    if value is not None:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "La fecha debe incluir información de zona horaria."
            )

    return value


# Parámetros recibidos junto con el archivo.
# El archivo se recibe mediante UploadFile de FastAPI.
class CargaMasivaParametros(SchemaBase):
    tipo_carga: TipoCarga
    tipo_certificado: TipoCertificado


# Error asociado a una fila del CSV.
class ErrorFilaResponse(SchemaBase):
    numero_fila: int = Field(
        ge=1,
        description="Número de línea del archivo donde se detectó el error.",
    )

    campo: str | None = Field(
        default=None,
        max_length=100,
    )

    mensaje: str = Field(
        min_length=1,
        max_length=500,
    )


# Resultado de la validación y previsualización.
class PrevisualizacionCargaResponse(SchemaBase):
    nombre_archivo: str = Field(
        min_length=1,
        max_length=150,
    )

    tipo_carga: TipoCarga
    tipo_certificado: TipoCertificado

    total_filas: int = Field(ge=0)
    filas_validas: int = Field(ge=0)
    filas_erroneas: int = Field(ge=0)

    muestra_filas: list[dict[str, str | None]] = Field(
        default_factory=list,
        max_length=MAX_FILAS_PREVISUALIZACION,
    )

    total_errores: int = Field(ge=0)

    errores: list[ErrorFilaResponse] = Field(
        default_factory=list,
        max_length=MAX_ERRORES_PREVISUALIZACION,
    )

    errores_omitidos: int = Field(ge=0)

    @field_validator("nombre_archivo")
    @classmethod
    def validar_nombre(cls, value: str) -> str:
        return validar_nombre_archivo_csv(value)

    @model_validator(mode="after")
    def validar_resumen(self):
        if self.filas_validas + self.filas_erroneas != self.total_filas:
            raise ValueError(
                "La suma de filas válidas y erróneas debe coincidir "
                "con el total de filas."
            )

        if len(self.errores) + self.errores_omitidos != self.total_errores:
            raise ValueError(
                "La cantidad de errores mostrados y omitidos "
                "debe coincidir con el total de errores."
            )

        return self


# Respuesta completa de un lote registrado.
# Corresponde a auditoria.lotes_carga.
class CargaMasivaResponse(SchemaBase):
    id: UUID
    corredora_id: UUID
    usuario_id: UUID

    nombre_archivo: str = Field(
        min_length=1,
        max_length=150,
    )

    hash_sha256: str = Field(
        min_length=64,
        max_length=64,
        pattern=r"^[a-fA-F0-9]{64}$",
    )

    total_filas: int = Field(ge=0)
    filas_procesadas: int = Field(ge=0)
    filas_actualizadas: int = Field(ge=0)
    filas_erroneas: int = Field(ge=0)

    estado: EstadoCarga

    errores_detalle: list[ErrorFilaResponse] = Field(
        default_factory=list,
    )

    iniciado_el: datetime
    finalizado_el: datetime | None = None

    @field_validator("nombre_archivo")
    @classmethod
    def validar_nombre(cls, value: str) -> str:
        return validar_nombre_archivo_csv(value)

    @field_validator("hash_sha256")
    @classmethod
    def normalizar_hash(cls, value: str) -> str:
        return value.lower()

    @field_validator("iniciado_el", "finalizado_el")
    @classmethod
    def validar_fechas(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        return validar_fecha_con_zona_horaria(value)

    @model_validator(mode="after")
    def validar_estado_y_fechas(self):
        if self.estado == "EN_PROCESO":
            if self.finalizado_el is not None:
                raise ValueError(
                    "Un lote en proceso no puede tener fecha de finalización."
                )

        else:
            if self.finalizado_el is None:
                raise ValueError(
                    "Un lote finalizado debe tener fecha de finalización."
                )

        if (
            self.finalizado_el is not None
            and self.finalizado_el < self.iniciado_el
        ):
            raise ValueError(
                "La fecha de finalización no puede ser anterior "
                "a la fecha de inicio."
            )

        return self

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# Respuesta resumida para el historial de cargas.
class CargaMasivaResumenResponse(SchemaBase):
    id: UUID

    nombre_archivo: str = Field(
        min_length=1,
        max_length=150,
    )

    total_filas: int = Field(ge=0)
    filas_procesadas: int = Field(ge=0)
    filas_actualizadas: int = Field(ge=0)
    filas_erroneas: int = Field(ge=0)

    estado: EstadoCarga

    iniciado_el: datetime
    finalizado_el: datetime | None = None

    @field_validator("nombre_archivo")
    @classmethod
    def validar_nombre(cls, value: str) -> str:
        return validar_nombre_archivo_csv(value)

    @field_validator("iniciado_el", "finalizado_el")
    @classmethod
    def validar_fechas(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        return validar_fecha_con_zona_horaria(value)

    @model_validator(mode="after")
    def validar_estado_y_fechas(self):
        if self.estado == "EN_PROCESO":
            if self.finalizado_el is not None:
                raise ValueError(
                    "Un lote en proceso no puede tener fecha de finalización."
                )

        else:
            if self.finalizado_el is None:
                raise ValueError(
                    "Un lote finalizado debe tener fecha de finalización."
                )

        if (
            self.finalizado_el is not None
            and self.finalizado_el < self.iniciado_el
        ):
            raise ValueError(
                "La fecha de finalización no puede ser anterior "
                "a la fecha de inicio."
            )

        return self

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )
