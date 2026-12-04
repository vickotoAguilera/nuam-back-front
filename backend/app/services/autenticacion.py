"""Casos de uso de autenticación, MFA y contexto de identidad."""

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

import jwt
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import (
    cifrar_estado_totp,
    crear_token,
    decodificar_token,
    descifrar_estado_totp,
    generar_secreto_totp,
    generar_uri_totp,
    hash_password,
    necesita_rehash,
    obtener_contador_totp_valido,
    verificar_password,
)
from app.models.core import Corredora, Rol, Usuario
from app.schemas.auth import LoginResponse


class ErrorAutenticacion(Exception):
    """Credenciales o sesión no válidas."""


class ErrorDesafioMFA(ErrorAutenticacion):
    """El desafío MFA no se puede completar."""


class ErrorCodigoMFA(ErrorAutenticacion):
    """El código TOTP no es válido."""


class MFAYaHabilitado(Exception):
    """El usuario ya tiene MFA habilitado."""


class ErrorPersistencia(RuntimeError):
    """No se pudo confirmar una operación de autenticación."""


@dataclass(frozen=True, slots=True)
class UsuarioContexto:
    """Identidad validada contra el estado vigente de la base de datos."""

    usuario: Usuario
    rol_nombre: str


def _confirmar_transaccion(db: Session) -> None:
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise ErrorPersistencia("No fue posible guardar la operación de autenticación.") from exc


def obtener_contexto_usuario(
    db: Session,
    usuario_id: UUID,
    *,
    bloquear_fila: bool = False,
) -> UsuarioContexto | None:
    """Obtiene un usuario sólo si cuenta, rol y corredora continúan activos."""
    consulta = (
        select(Usuario, Rol.nombre)
        .join(Rol, Rol.id == Usuario.rol_id)
        .join(Corredora, Corredora.id == Usuario.corredora_id)
        .where(
            Usuario.id == usuario_id,
            Usuario.activo.is_(True),
            Rol.activo.is_(True),
            Corredora.activo.is_(True),
        )
    )
    if bloquear_fila:
        consulta = consulta.with_for_update(of=Usuario)
    fila = db.execute(consulta).one_or_none()
    if fila is None:
        return None
    usuario, rol_nombre = fila
    return UsuarioContexto(usuario=usuario, rol_nombre=rol_nombre)


def iniciar_sesion(db: Session, *, correo: str, password: str) -> LoginResponse:
    """Valida credenciales y emite acceso o un desafío MFA, nunca ambos."""
    consulta = (
        select(Usuario, Rol.nombre, Rol.activo, Corredora.activo)
        .join(Rol, Rol.id == Usuario.rol_id)
        .join(Corredora, Corredora.id == Usuario.corredora_id)
        .where(Usuario.correo == correo.strip().casefold())
    )
    fila = db.execute(consulta).one_or_none()

    if fila is None:
        verificar_password(password, None)
        raise ErrorAutenticacion("Correo o contraseña incorrectos.")

    usuario, _nombre_rol, rol_activo, corredora_activa = fila
    password_valida = verificar_password(password, usuario.hash_password)
    if not password_valida or not usuario.activo or not rol_activo or not corredora_activa:
        raise ErrorAutenticacion("Correo o contraseña incorrectos.")

    if necesita_rehash(usuario.hash_password):
        usuario.hash_password = hash_password(password)

    if usuario.mfa_habilitado:
        if not usuario.mfa_secreto:
            db.rollback()
            raise ErrorPersistencia("La cuenta tiene MFA activo, pero no tiene un secreto configurado.")
        token, expires_in = crear_token(usuario.id, uso="mfa")
        _confirmar_transaccion(db)
        return LoginResponse(mfa_requerido=True, mfa_token=token, expires_in=expires_in)

    token, expires_in = crear_token(usuario.id, uso="access")
    usuario.ultimo_acceso = datetime.now(timezone.utc)
    _confirmar_transaccion(db)
    return LoginResponse(mfa_requerido=False, access_token=token, expires_in=expires_in)


def verificar_desafio_mfa(
    db: Session,
    *,
    mfa_token: str,
    codigo_mfa: str,
) -> LoginResponse:
    """Completa el segundo factor y emite el token de acceso definitivo."""
    try:
        claims = decodificar_token(mfa_token, uso_esperado="mfa")
        usuario_id = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, KeyError) as exc:
        raise ErrorDesafioMFA("El desafío MFA expiró o no es válido.") from exc

    contexto = obtener_contexto_usuario(db, usuario_id, bloquear_fila=True)
    if contexto is None:
        raise ErrorDesafioMFA("El desafío MFA expiró o no es válido.")

    usuario = contexto.usuario
    if not usuario.mfa_habilitado or not usuario.mfa_secreto:
        raise ErrorDesafioMFA("El desafío MFA expiró o no es válido.")

    secreto, ultimo_contador, ultimo_iat_mfa = descifrar_estado_totp(usuario.mfa_secreto)
    contador_valido = obtener_contador_totp_valido(secreto, codigo_mfa)
    if (
        contador_valido is None
        or contador_valido <= ultimo_contador
        or int(claims["iat"]) <= ultimo_iat_mfa
    ):
        raise ErrorCodigoMFA("El código o desafío MFA ya fue utilizado o no es válido.")

    token, expires_in = crear_token(usuario.id, uso="access")
    usuario.mfa_secreto = cifrar_estado_totp(
        secreto,
        ultimo_contador=contador_valido,
        ultimo_iat_mfa=int(claims["iat"]),
    )
    usuario.ultimo_acceso = datetime.now(timezone.utc)
    _confirmar_transaccion(db)
    return LoginResponse(mfa_requerido=False, access_token=token, expires_in=expires_in)


def iniciar_configuracion_mfa(db: Session, contexto: UsuarioContexto) -> dict[str, str]:
    """Genera un secreto MFA pendiente y devuelve los datos para enrolar la app."""
    usuario = contexto.usuario
    if usuario.mfa_habilitado:
        raise MFAYaHabilitado("MFA ya está habilitado para esta cuenta.")

    secreto = generar_secreto_totp()
    usuario.mfa_secreto = cifrar_estado_totp(secreto)
    _confirmar_transaccion(db)
    return {
        "secreto": secreto,
        "uri_otpauth": generar_uri_totp(secreto, correo=usuario.correo),
    }


def confirmar_configuracion_mfa(
    db: Session,
    contexto: UsuarioContexto,
    *,
    codigo_mfa: str,
) -> None:
    """Activa MFA sólo después de verificar el primer código del autenticador."""
    usuario = contexto.usuario
    if usuario.mfa_habilitado:
        raise MFAYaHabilitado("MFA ya está habilitado para esta cuenta.")
    if not usuario.mfa_secreto:
        raise ErrorCodigoMFA("Primero debe iniciar la configuración de MFA.")

    secreto, ultimo_contador, ultimo_iat_mfa = descifrar_estado_totp(usuario.mfa_secreto)
    contador_valido = obtener_contador_totp_valido(secreto, codigo_mfa)
    if contador_valido is None or contador_valido <= ultimo_contador:
        raise ErrorCodigoMFA("El código de autenticación no es válido o ya fue utilizado.")

    usuario.mfa_secreto = cifrar_estado_totp(
        secreto,
        ultimo_contador=contador_valido,
        ultimo_iat_mfa=ultimo_iat_mfa,
    )
    usuario.mfa_habilitado = True
    _confirmar_transaccion(db)
