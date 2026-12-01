"""Repositorio de acceso a datos para factores tributarios mensuales."""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tributario import FactoresMensuales
from app.repositories.base import RepositorioBase


class FactoresRepositorio(RepositorioBase[FactoresMensuales]):
    """Gestiona registros de factores asociados a calificaciones."""

    CAMPOS_FACTORES = frozenset(f"factor_{numero:02d}" for numero in range(8, 38))

    def __init__(self, session: Session) -> None:
        super().__init__(session, FactoresMensuales)

    def obtener_por_id_y_calificacion(
        self, factor_id: UUID, calificacion_id: UUID
    ) -> FactoresMensuales | None:
        consulta = select(FactoresMensuales).where(
            FactoresMensuales.id == factor_id,
            FactoresMensuales.calificacion_id == calificacion_id,
        )
        return self.ejecutar_primero(consulta)

    def listar_por_calificacion(
        self,
        calificacion_id: UUID,
        *,
        limite: int = 100,
        desplazamiento: int = 0,
    ) -> list[FactoresMensuales]:
        if not 1 <= limite <= 500:
            raise ValueError("El límite debe estar entre 1 y 500.")
        if desplazamiento < 0:
            raise ValueError("El desplazamiento no puede ser negativo.")
        consulta = (
            select(FactoresMensuales)
            .where(FactoresMensuales.calificacion_id == calificacion_id)
            .order_by(FactoresMensuales.creado_el.desc(), FactoresMensuales.id.desc())
            .limit(limite)
            .offset(desplazamiento)
        )
        return self.ejecutar_todos(consulta)

    def crear(
        self, *, calificacion_id: UUID, valores: dict[str, Decimal] | None = None
    ) -> FactoresMensuales:
        valores = valores or {}
        self._validar_campos(valores)
        entidad = FactoresMensuales(calificacion_id=calificacion_id, **valores)
        return self.agregar(entidad)

    def actualizar_factores(
        self,
        factor_id: UUID,
        calificacion_id: UUID,
        valores: dict[str, Decimal],
    ) -> FactoresMensuales | None:
        if not valores:
            raise ValueError("Debe proporcionar al menos un factor.")
        self._validar_campos(valores)
        entidad = self.obtener_por_id_y_calificacion(factor_id, calificacion_id)
        if entidad is None:
            return None
        for campo, valor in valores.items():
            setattr(entidad, campo, valor)
        self.session.flush()
        return entidad

    @classmethod
    def _validar_campos(cls, valores: dict[str, Decimal]) -> None:
        invalidos = set(valores) - cls.CAMPOS_FACTORES
        if invalidos:
            raise ValueError(
                "Campos de factores no permitidos: " + ", ".join(sorted(invalidos))
            )
        for campo, valor in valores.items():
            if not isinstance(valor, Decimal):
                raise TypeError(f"El valor de {campo} debe ser Decimal.")
