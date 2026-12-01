
import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)


TokenType = Literal["bearer"]


def normalizar_correo(value):
    if isinstance(value, str):
        return value.strip().casefold()
    return value


def validar_fecha_con_zona_horaria(
    value: datetime | None,
) -> datetime | None:
    if value is not None:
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
# INICIO DE SESIÓN
# ---------------------------------------------------------

class LoginRequest(SchemaBase):
    correo: EmailStr
    password: SecretStr = Field(
        min_length=1,
        max_length=128,
    )

    @field_validator("correo", mode="before")
    @classmethod
    def normalizar_email(cls, value):
        return normalizar_correo(value)


# ---------------------------------------------------------
# RESPUESTA DE AUTENTICACIÓN
# ---------------------------------------------------------

class LoginResponse(SchemaBase):
    mfa_requerido: bool

    mfa_token: str | None = Field(
        default=None,
        min_length=1,
        max_length=4096,
    )

    access_token: str | None = Field(
        default=None,
        min_length=1,
        max_length=4096,
    )

    token_type: TokenType = "bearer"

    @model_validator(mode="after")
    def validar_respuesta_autenticacion(self):
        if self.mfa_requerido:
            if self.mfa_token is None:
                raise ValueError(
                    "Se requiere un token temporal para completar MFA."
                )

            if self.access_token is not None:
                raise ValueError(
                    "No se debe emitir un token de acceso antes "
                    "de completar MFA."
                )
        else:
            if self.access_token is None:
                raise ValueError(
                    "Se requiere un token de acceso."
                )

            if self.mfa_token is not None:
                raise ValueError(
                    "No debe emitirse un token MFA cuando no se requiere."
                )

        return self


# ---------------------------------------------------------
# VERIFICACIÓN MFA
# ---------------------------------------------------------

class MFARequest(SchemaBase):
    mfa_token: SecretStr = Field(
        min_length=1,
        max_length=4096,
    )

    codigo_mfa: SecretStr

    @field_validator("codigo_mfa")
    @classmethod
    def validar_codigo_mfa(cls, value: SecretStr) -> SecretStr:
        codigo = value.get_secret_value()

        if re.fullmatch(r"[0-9]{6,8}", codigo) is None:
            raise ValueError(
                "El código MFA debe contener entre 6 y 8 dígitos."
            )

        return value


# ---------------------------------------------------------
# TOKEN DE ACCESO
# ---------------------------------------------------------

class TokenResponse(SchemaBase):
    access_token: str = Field(
        min_length=1,
        max_length=4096,
    )

    token_type: TokenType = "bearer"

    expires_in: int = Field(gt=0)


# ---------------------------------------------------------
# USUARIO AUTENTICADO
# ---------------------------------------------------------

class UsuarioAutenticadoResponse(SchemaBase):
    id: UUID
    corredora_id: UUID
    rol_id: int = Field(gt=0)

    rol_nombre: str = Field(
        min_length=1,
        max_length=50,
    )

    nombre_completo: str = Field(
        min_length=2,
        max_length=120,
    )

    correo: EmailStr

    mfa_habilitado: bool
    activo: bool

    ultimo_acceso: datetime | None = None
    creado_el: datetime

    @field_validator("correo", mode="before")
    @classmethod
    def normalizar_email(cls, value):
        return normalizar_correo(value)

    @field_validator("ultimo_acceso", "creado_el")
    @classmethod
    def validar_fechas(cls, value):
        return validar_fecha_con_zona_horaria(value)

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )
