"""Acceso a datos para roles (core.roles)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.core import Rol
from app.repositories.base import RepositorioBase


class RolRepositorio(RepositorioBase[Rol]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Rol)

    def obtener_por_nombre(self, nombre: str) -> Rol | None:
        consulta = select(Rol).where(Rol.nombre == nombre.strip().upper())
        return self.ejecutar_primero(consulta)

    def listar(self, *, solo_activos: bool = True) -> list[Rol]:
        consulta = select(Rol)
        if solo_activos:
            consulta = consulta.where(Rol.activo.is_(True))
        consulta = consulta.order_by(Rol.nombre.asc())
        return self.ejecutar_todos(consulta)

    def crear(self, *, nombre: str, descripcion: str | None = None) -> Rol:
        entidad = Rol(
            nombre=nombre.strip().upper(),
            descripcion=descripcion.strip() if descripcion else None,
        )
        return self.agregar(entidad)

    def cambiar_estado(self, identificador: int, activo: bool) -> Rol | None:
        entidad = self.obtener_por_id(identificador)
        if entidad is None:
            return None
        entidad.activo = activo
        self.session.flush()
        return entidad
