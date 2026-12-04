"""Dependencias de autenticación y contexto multiempresa."""

from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ErrorConfiguracionSeguridad, decodificar_token
from app.services.autenticacion import UsuarioContexto, obtener_contexto_usuario

_bearer = HTTPBearer(auto_error=False, scheme_name="BearerAuth")


def get_current_user(
    credenciales: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> UsuarioContexto:
    """Valida el JWT y revalida usuario, rol y corredora contra PostgreSQL."""
    if credenciales is None or credenciales.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticación requerida.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = decodificar_token(credenciales.credentials, uso_esperado="access")
        usuario_id = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    except ErrorConfiguracionSeguridad:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La autenticación no está configurada correctamente.",
        ) from None

    try:
        contexto = obtener_contexto_usuario(db, usuario_id)
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No fue posible validar la sesión contra la base de datos.",
        ) from None

    if contexto is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La sesión ya no es válida.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return contexto


def get_current_corredora_id(
    contexto: UsuarioContexto = Depends(get_current_user),
) -> UUID:
    """Obtiene el tenant exclusivamente desde la identidad validada."""
    return contexto.usuario.corredora_id


def get_current_user_id(
    contexto: UsuarioContexto = Depends(get_current_user),
) -> UUID:
    """Obtiene el identificador del usuario desde la identidad validada."""
    return contexto.usuario.id


def exigir_roles(*roles_permitidos: str):
    """Construye una dependencia de autorización usando nombres del catálogo."""
    permitidos = {
        rol.strip().casefold()
        for rol in roles_permitidos
        if isinstance(rol, str) and rol.strip()
    }
    if not permitidos:
        raise ValueError("Debe indicarse al menos un rol permitido.")

    def comprobar_rol(
        contexto: UsuarioContexto = Depends(get_current_user),
    ) -> UsuarioContexto:
        if contexto.rol_nombre.strip().casefold() not in permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El rol del usuario no permite realizar esta operación.",
            )
        return contexto

    return comprobar_rol
