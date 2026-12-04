"""Registro de rutas de API y aplicación de autenticación."""

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import get_current_user
from app.api.routes import (
    auditoria,
    auth,
    calificaciones,
    calculos,
    cargas_masivas,
    reportes,
    usuarios,
)

api_router = APIRouter()

# El login y los endpoints de MFA deben permanecer accesibles sin sesión.
api_router.include_router(auth.router)

# Todos los módulos de negocio requieren identidad vigente.
# La dependencia vuelve a consultar PostgreSQL y rechaza usuarios, roles
# o corredoras inactivos antes de ejecutar cualquier endpoint.
DEPENDENCIAS_AUTENTICADAS = [Depends(get_current_user)]

api_router.include_router(
    calificaciones.router,
    dependencies=DEPENDENCIAS_AUTENTICADAS,
)
api_router.include_router(
    calculos.router,
    dependencies=DEPENDENCIAS_AUTENTICADAS,
)
api_router.include_router(
    cargas_masivas.router,
    dependencies=DEPENDENCIAS_AUTENTICADAS,
)
api_router.include_router(
    usuarios.router,
    dependencies=DEPENDENCIAS_AUTENTICADAS,
)
api_router.include_router(
    auditoria.router,
    dependencies=DEPENDENCIAS_AUTENTICADAS,
)
api_router.include_router(
    reportes.router,
    dependencies=DEPENDENCIAS_AUTENTICADAS,
)
