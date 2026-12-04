"""Contratos HTTP para autenticación, MFA y sesión del usuario."""

import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator, model_validator


TokenType = Literal["bearer"]


def normalizar_correo(value):
    if isinstance(value, str):
        return value.strip().casefold()
    return value


def validar_fecha_con_zona_horaria(value: datetime | None) -> datetime | None:
    if value is not None and (value.tzinfo is None or value.utcoffset() is None):
        raise ValueError("La fecha debe incluir información de zona horaria.")
    return value


class SchemaBase(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class LoginRequest(SchemaBase):
    correo: EmailStr
    password: SecretStr = Field(min_length=1, max_length=128)

    @field_validator("correo", mode="before")
    @classmethod
    def normalizar_email(cls, value):
        return normalizar_correo(value)


class LoginResponse(SchemaBase):
    mfa_requerido: bool
    mfa_token: str | None = Field(default=None, min_length=1, max_length=4096)
    access_token: str | None = Field(default=None, min_length=1, max_length=4096)
    token_type: TokenType = "bearer"
    expires_in: int = Field(gt=0)

    @model_validator(mode="after")
    def validar_respuesta_autenticacion(self):
        if self.mfa_requerido:
            if self.mfa_token is None or self.access_token is not None:
                raise ValueError("La respuesta MFA debe contener sólo un token temporal.")
        elif self.access_token is None or self.mfa_token is not None:
            raise ValueError("La respuesta debe contener sólo un token de acceso.")
        return self


class MFARequest(SchemaBase):
    mfa_token: SecretStr = Field(min_length=1, max_length=4096)
    codigo_mfa: SecretStr = Field(min_length=6, max_length=6)

    @field_validator("codigo_mfa")
    @classmethod
    def validar_codigo_mfa(cls, value: SecretStr) -> SecretStr:
        if re.fullmatch(r"[0-9]{6}", value.get_secret_value()) is None:
            raise ValueError("El código MFA debe contener exactamente 6 dígitos.")
        return value


class MFASetupResponse(SchemaBase):
    secreto: str = Field(min_length=32, max_length=64)
    uri_otpauth: str = Field(min_length=1, max_length=2048)
    algoritmo: Literal["SHA1"] = "SHA1"
    digitos: Literal[6] = 6
    periodo_segundos: Literal[30] = 30


class MFAConfirmRequest(SchemaBase):
    codigo_mfa: SecretStr = Field(min_length=6, max_length=6)

    @field_validator("codigo_mfa")
    @classmethod
    def validar_codigo_mfa(cls, value: SecretStr) -> SecretStr:
        if re.fullmatch(r"[0-9]{6}", value.get_secret_value()) is None:
            raise ValueError("El código MFA debe contener exactamente 6 dígitos.")
        return value


class MFAStatusResponse(SchemaBase):
    mfa_habilitado: bool
    mensaje: str


class TokenResponse(SchemaBase):
    access_token: str = Field(min_length=1, max_length=4096)
    token_type: TokenType = "bearer"
    expires_in: int = Field(gt=0)


class UsuarioAutenticadoResponse(SchemaBase):
    id: UUID
    corredora_id: UUID
    rol_id: int = Field(gt=0)
    rol_nombre: str = Field(min_length=1, max_length=50)
    nombre_completo: str = Field(min_length=2, max_length=120)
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

    model_config = ConfigDict(from_attributes=True, extra="forbid", str_strip_whitespace=True)
