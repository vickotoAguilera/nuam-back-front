
from datetime import datetime
from typing import Annotated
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


PositiveRoleId = Annotated[int, Field(gt=0)]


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


def normalizar_correo(value):
    if isinstance(value, str):
        return value.strip().casefold()

    return value


class SchemaBase(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# CREACIÓN DE USUARIOS
# ---------------------------------------------------------

class UsuarioCreate(SchemaBase):
    """
    Datos necesarios para registrar un usuario.

    La corredora se determina mediante el contexto
    de autorización del backend.

    La contraseña se recibe para generar su hash
    en el servicio correspondiente.
    """

    nombre_completo: str = Field(
        min_length=2,
        max_length=120,
    )

    correo: EmailStr

    rol_id: PositiveRoleId

    password: SecretStr

    @field_validator("correo", mode="before")
    @classmethod
    def normalizar_email(cls, value):
        return normalizar_correo(value)

    @field_validator("password")
    @classmethod
    def validar_password(cls, value: SecretStr) -> SecretStr:
        password = value.get_secret_value()

        if len(password) < 12:
            raise ValueError(
                "La contraseña inicial debe tener al menos 12 caracteres."
            )

        if len(password) > 128:
            raise ValueError(
                "La contraseña no puede superar 128 caracteres."
            )

        if password.isspace():
            raise ValueError(
                "La contraseña no puede contener solo espacios."
            )

        return value


# ---------------------------------------------------------
# ACTUALIZACIÓN DE INFORMACIÓN DEL USUARIO
# ---------------------------------------------------------

class UsuarioUpdate(SchemaBase):
    """
    Actualización parcial del perfil.

    Los campos no enviados permanecen sin cambios.
    Para cambiar contraseña, rol o estado existen
    operaciones independientes.
    """

    nombre_completo: str | None = Field(
        default=None,
        min_length=2,
        max_length=120,
    )

    correo: EmailStr | None = None

    @field_validator("correo", mode="before")
    @classmethod
    def normalizar_email(cls, value):
        if value is None:
            return value

        return normalizar_correo(value)

    @model_validator(mode="after")
    def validar_actualizacion(self):
        if not self.model_fields_set:
            raise ValueError(
                "Debe proporcionar al menos un campo para actualizar."
            )

        for campo in self.model_fields_set:
            if getattr(self, campo) is None:
                raise ValueError(
                    f"El campo {campo} no puede ser nulo."
                )

        return self


# ---------------------------------------------------------
# ACTIVACIÓN Y DESACTIVACIÓN
# ---------------------------------------------------------

class UsuarioEstadoUpdate(SchemaBase):
    """
    Permite activar o desactivar un usuario.

    Se utiliza baja lógica mediante el campo activo.
    """

    activo: bool


# ---------------------------------------------------------
# ASIGNACIÓN DE ROLES
# ---------------------------------------------------------

class UsuarioRolUpdate(SchemaBase):
    rol_id: PositiveRoleId


# ---------------------------------------------------------
# CAMBIO DE CONTRASEÑA
# ---------------------------------------------------------

class UsuarioPasswordChangeRequest(BaseModel):
    """
    Solicitud de cambio de contraseña.

    La verificación de la contraseña actual y el
    almacenamiento del nuevo hash corresponden al servicio.
    """

    model_config = ConfigDict(extra="forbid")

    password_actual: SecretStr
    password_nueva: SecretStr

    @field_validator("password_nueva")
    @classmethod
    def validar_password_nueva(
        cls,
        value: SecretStr,
    ) -> SecretStr:

        password = value.get_secret_value()

        if len(password) < 12:
            raise ValueError(
                "La nueva contraseña debe tener al menos 12 caracteres."
            )

        if len(password) > 128:
            raise ValueError(
                "La nueva contraseña no puede superar 128 caracteres."
            )

        if password.isspace():
            raise ValueError(
                "La contraseña no puede contener solo espacios."
            )

        return value

    @model_validator(mode="after")
    def validar_password_distintas(self):
        password_actual = self.password_actual.get_secret_value()
        password_nueva = self.password_nueva.get_secret_value()

        if password_actual == password_nueva:
            raise ValueError(
                "La nueva contraseña debe ser diferente de la actual."
            )

        return self


# ---------------------------------------------------------
# RESPUESTA DE ROLES
# ---------------------------------------------------------

class RolResponse(SchemaBase):
    """
    Representación de core.roles.
    """

    id: int = Field(gt=0)

    nombre: str = Field(
        min_length=1,
        max_length=50,
    )

    descripcion: str | None = None

    activo: bool

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# RESPUESTA DE USUARIOS
# ---------------------------------------------------------

class UsuarioResponse(SchemaBase):
    """
    Datos públicos del usuario.

    rol_nombre se obtiene mediante JOIN con core.roles.
    No es una columna de core.usuarios.
    """

    id: UUID
    corredora_id: UUID
    rol_id: PositiveRoleId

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


# ---------------------------------------------------------
# FILTROS Y PAGINACIÓN DE USUARIOS
# ---------------------------------------------------------

class UsuarioFiltros(SchemaBase):
    activo: bool | None = None

    rol_id: PositiveRoleId | None = None

    busqueda: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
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


class UsuarioListadoResponse(SchemaBase):
    items: list[UsuarioResponse]

    total: int = Field(ge=0)

    limit: int = Field(
        ge=1,
        le=100,
    )

    offset: int = Field(ge=0)


# ---------------------------------------------------------
# LISTADO DE ROLES
# ---------------------------------------------------------

class RolListadoResponse(SchemaBase):
    items: list[RolResponse]

    total: int = Field(ge=0)
