"""Acceso a datos para corredoras (core.corredoras)."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.core import Corredora
from app.repositories.base import RepositorioBase


class CorredoraRepositorio(RepositorioBase[Corredora]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Corredora)

    def obtener_por_codigo(self, codigo: str) -> Corredora | None:
        consulta = select(Corredora).where(Corredora.codigo_corredora == codigo.strip().upper())
        return self.ejecutar_primero(consulta)

    def obtener_por_rut(self, rut: str) -> Corredora | None:
        consulta = select(Corredora).where(Corredora.rut == rut.strip())
        return self.ejecutar_primero(consulta)

    def listar(self, *, solo_activas: bool = True, limite: int = 100, desplazamiento: int = 0) -> list[Corredora]:
        consulta = select(Corredora)
        if solo_activas:
            consulta = consulta.where(Corredora.activo.is_(True))
        consulta = consulta.order_by(Corredora.razon_social.asc()).limit(limite).offset(desplazamiento)
        return self.ejecutar_todos(consulta)

    def crear(self, *, codigo_corredora: str, razon_social: str, rut: str, pais: str = "CHL") -> Corredora:
        entidad = Corredora(
            codigo_corredora=codigo_corredora.strip().upper(),
            razon_social=razon_social.strip(),
            rut=rut.strip(),
            pais=pais.strip().upper(),
        )
        return self.agregar(entidad)

    def cambiar_estado(self, identificador: UUID, activo: bool) -> Corredora | None:
        entidad = self.obtener_por_id(identificador)
        if entidad is None:
            return None
        entidad.activo = activo
        self.session.flush()
        return entidad
