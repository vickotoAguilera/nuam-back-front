"""Primitivas compartidas para repositorios SQLAlchemy.

Los repositorios no confirman ni revierten transacciones. Esa responsabilidad
pertenece a la capa de servicios, que coordina cada caso de uso.
"""

from typing import Any, Generic, TypeVar

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models.base import Base

Modelo = TypeVar("Modelo", bound=Base)


class RepositorioBase(Generic[Modelo]):
    """Operaciones de consulta comunes sin imponer políticas de negocio."""

    def __init__(self, session: Session, modelo: type[Modelo]) -> None:
        self.session = session
        self.modelo = modelo

    def obtener_por_id(self, identificador: Any) -> Modelo | None:
        return self.session.get(self.modelo, identificador)

    def agregar(self, entidad: Modelo, *, sincronizar: bool = True) -> Modelo:
        self.session.add(entidad)
        if sincronizar:
            self.session.flush()
        return entidad

    def ejecutar_primero(self, consulta: Select[Any]) -> Modelo | None:
        return self.session.scalars(consulta).first()

    def ejecutar_todos(self, consulta: Select[Any]) -> list[Modelo]:
        return list(self.session.scalars(consulta).all())

    def contar_consulta(self, consulta: Select[Any]) -> int:
        return len(self.session.scalars(consulta).all())

    @staticmethod
    def consulta_base(modelo: type[Modelo]) -> Select[Any]:
        return select(modelo)
