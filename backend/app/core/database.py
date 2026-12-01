"""Motor PostgreSQL y ciclo de vida de sesiones SQLAlchemy."""

from collections.abc import Generator
from functools import lru_cache

from fastapi import HTTPException, status
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _normalizar_url_postgresql(database_url: str) -> str:
    """Fuerza psycopg 3 aunque la URL use el esquema clásico de SQLAlchemy."""
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgresql+psycopg://"):
        return database_url
    raise RuntimeError(
        "DATABASE_URL debe utilizar PostgreSQL. Se admite postgresql:// o "
        "postgresql+psycopg:// con el controlador psycopg 3."
    )


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Crea el motor al primer uso de la base de datos, no al importar la API."""
    database_url = get_settings().database_url
    if not database_url:
        raise RuntimeError("La variable de entorno DATABASE_URL no está configurada.")

    return create_engine(
        _normalizar_url_postgresql(database_url),
        echo=get_settings().database_echo,
        pool_pre_ping=True,
        pool_recycle=1800,
    )


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Devuelve la fábrica de sesiones asociada al motor único del proceso."""
    return sessionmaker(
        bind=get_engine(),
        class_=Session,
        autoflush=False,
        expire_on_commit=False,
    )


def get_db() -> Generator[Session, None, None]:
    """Abre una sesión por solicitud y garantiza su cierre."""
    try:
        session = get_session_factory()()
    except (RuntimeError, SQLAlchemyError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No fue posible inicializar la conexión con la base de datos.",
        ) from exc

    try:
        yield session
    finally:
        session.close()


def cerrar_conexiones() -> None:
    """Libera el pool y permite reconstruir el motor (útil en apagado y pruebas)."""
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    get_session_factory.cache_clear()
    get_engine.cache_clear()
