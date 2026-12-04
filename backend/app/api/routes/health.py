
"""Endpoints de salud y disponibilidad de la API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter()


@router.get("/")
def root():
    """Comprueba que la API está respondiendo."""
    return {
        "message": "API del Mantenedor de Calificaciones Tributarias",
        "status": "online",
    }


@router.get("/health", tags=["Health"])
def health_check():
    """Comprueba que el proceso de la API está activo."""
    return {
        "status": "healthy",
    }


@router.get("/health/ready", tags=["Health"])
def readiness_check(db: Session = Depends(get_db)):
    """Comprueba que la API puede ejecutar consultas en PostgreSQL."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "not_ready",
                "database": "unavailable",
            },
        ) from exc

    return {
        "status": "ready",
        "database": "connected",
    }
