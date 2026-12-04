"""Endpoints de autenticación, MFA y consulta de identidad."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.database import get_db
from app.core.security import ErrorConfiguracionSeguridad
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    MFAConfirmRequest,
    MFARequest,
    MFASetupResponse,
    MFAStatusResponse,
    UsuarioAutenticadoResponse,
)
from app.services.autenticacion import (
    ErrorAutenticacion,
    ErrorCodigoMFA,
    ErrorDesafioMFA,
    ErrorPersistencia,
    MFAYaHabilitado,
    UsuarioContexto,
    confirmar_configuracion_mfa,
    iniciar_configuracion_mfa,
    iniciar_sesion,
    verificar_desafio_mfa,
)

router = APIRouter(prefix="/auth", tags=["Autenticacion"])


def _marcar_no_cache(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


def _error_db(db: Session, exc: Exception) -> HTTPException:
    db.rollback()
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="No fue posible completar la operación de autenticación.",
    )


@router.post("/login", response_model=LoginResponse)
def iniciar_sesion_endpoint(
    solicitud: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Valida correo y contraseña; exige MFA cuando está habilitado."""
    _marcar_no_cache(response)
    try:
        resultado = iniciar_sesion(
            db,
            correo=str(solicitud.correo),
            password=solicitud.password.get_secret_value(),
        )
    except ErrorAutenticacion as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except (ErrorPersistencia, ErrorConfiguracionSeguridad, SQLAlchemyError) as exc:
        raise _error_db(db, exc) from exc
    return resultado


@router.post("/mfa/verify", response_model=LoginResponse)
def verificar_mfa_endpoint(
    solicitud: MFARequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Completa un desafío MFA emitido por el endpoint de login."""
    _marcar_no_cache(response)
    try:
        resultado = verificar_desafio_mfa(
            db,
            mfa_token=solicitud.mfa_token.get_secret_value(),
            codigo_mfa=solicitud.codigo_mfa.get_secret_value(),
        )
    except (ErrorDesafioMFA, ErrorCodigoMFA) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El desafío o el código MFA no son válidos.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except (ErrorPersistencia, ErrorConfiguracionSeguridad, SQLAlchemyError) as exc:
        raise _error_db(db, exc) from exc
    return resultado


@router.get("/me", response_model=UsuarioAutenticadoResponse)
def usuario_actual(
    response: Response,
    contexto: UsuarioContexto = Depends(get_current_user),
):
    """Devuelve la identidad vigente asociada al token de acceso."""
    _marcar_no_cache(response)
    usuario = contexto.usuario
    return UsuarioAutenticadoResponse(
        id=usuario.id,
        corredora_id=usuario.corredora_id,
        rol_id=usuario.rol_id,
        rol_nombre=contexto.rol_nombre,
        nombre_completo=usuario.nombre_completo,
        correo=usuario.correo,
        mfa_habilitado=usuario.mfa_habilitado,
        activo=usuario.activo,
        ultimo_acceso=usuario.ultimo_acceso,
        creado_el=usuario.creado_el,
    )


@router.post("/mfa/setup", response_model=MFASetupResponse)
def configurar_mfa(
    response: Response,
    contexto: UsuarioContexto = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Genera un secreto TOTP pendiente; requiere sesión de acceso válida."""
    _marcar_no_cache(response)
    try:
        return iniciar_configuracion_mfa(db, contexto)
    except MFAYaHabilitado as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except (ErrorPersistencia, ErrorConfiguracionSeguridad, SQLAlchemyError) as exc:
        raise _error_db(db, exc) from exc


@router.post("/mfa/confirm", response_model=MFAStatusResponse)
def confirmar_mfa(
    solicitud: MFAConfirmRequest,
    response: Response,
    contexto: UsuarioContexto = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Activa MFA después de comprobar el primer código TOTP."""
    _marcar_no_cache(response)
    try:
        confirmar_configuracion_mfa(
            db,
            contexto,
            codigo_mfa=solicitud.codigo_mfa.get_secret_value(),
        )
    except MFAYaHabilitado as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ErrorCodigoMFA as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except (ErrorPersistencia, ErrorConfiguracionSeguridad, SQLAlchemyError) as exc:
        raise _error_db(db, exc) from exc
    return MFAStatusResponse(mfa_habilitado=True, mensaje="MFA habilitado correctamente.")
