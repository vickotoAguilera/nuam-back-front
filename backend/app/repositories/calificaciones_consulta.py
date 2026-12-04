"""Consultas de lectura del mantenedor de calificaciones tributarias."""

from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.core import Instrumento
from app.models.tributario import (
    CalificacionCabecera,
    EventoCapital,
    FactoresMensuales,
)


class CalificacionesConsultaRepositorio:
    """Consultas de calificaciones con aislamiento obligatorio por corredora."""

    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _consulta_base(
        *,
        corredora_id: UUID,
        mercado: str | None = None,
        origen_datos: str | None = None,
        ejercicio_tributario: int | None = None,
    ) -> Select:
        consulta = (
            select(CalificacionCabecera, EventoCapital, Instrumento)
            .join(
                EventoCapital,
                EventoCapital.id == CalificacionCabecera.evento_id,
            )
            .join(
                Instrumento,
                Instrumento.id == EventoCapital.instrumento_id,
            )
            .where(CalificacionCabecera.corredora_id == corredora_id)
        )

        if mercado is not None:
            consulta = consulta.where(Instrumento.mercado == mercado)
        if origen_datos is not None:
            consulta = consulta.where(
                CalificacionCabecera.origen_datos == origen_datos
            )
        if ejercicio_tributario is not None:
            consulta = consulta.where(
                EventoCapital.ejercicio_tributario == ejercicio_tributario
            )

        return consulta

    def listar(
        self,
        *,
        corredora_id: UUID,
        mercado: str | None,
        origen_datos: str | None,
        ejercicio_tributario: int | None,
        limite: int,
        desplazamiento: int,
    ) -> tuple[list[tuple[CalificacionCabecera, EventoCapital, Instrumento]], int]:
        """Lista y cuenta calificaciones aplicando los mismos filtros y tenant."""
        consulta = self._consulta_base(
            corredora_id=corredora_id,
            mercado=mercado,
            origen_datos=origen_datos,
            ejercicio_tributario=ejercicio_tributario,
        )

        consulta_total = (
            select(func.count(CalificacionCabecera.id))
            .select_from(CalificacionCabecera)
            .join(
                EventoCapital,
                EventoCapital.id == CalificacionCabecera.evento_id,
            )
            .join(
                Instrumento,
                Instrumento.id == EventoCapital.instrumento_id,
            )
            .where(CalificacionCabecera.corredora_id == corredora_id)
        )
        if mercado is not None:
            consulta_total = consulta_total.where(Instrumento.mercado == mercado)
        if origen_datos is not None:
            consulta_total = consulta_total.where(
                CalificacionCabecera.origen_datos == origen_datos
            )
        if ejercicio_tributario is not None:
            consulta_total = consulta_total.where(
                EventoCapital.ejercicio_tributario == ejercicio_tributario
            )

        total = self.session.scalar(consulta_total) or 0
        filas = self.session.execute(
            consulta
            .order_by(
                CalificacionCabecera.creado_el.desc(),
                CalificacionCabecera.id.desc(),
            )
            .limit(limite)
            .offset(desplazamiento)
        ).all()

        return [(fila[0], fila[1], fila[2]) for fila in filas], total

    def obtener_por_id(
        self,
        *,
        calificacion_id: UUID,
        corredora_id: UUID,
    ) -> tuple[CalificacionCabecera, EventoCapital, Instrumento] | None:
        """Obtiene el detalle sólo dentro de la corredora autenticada."""
        consulta = self._consulta_base(corredora_id=corredora_id).where(
            CalificacionCabecera.id == calificacion_id
        )
        fila = self.session.execute(consulta).one_or_none()
        if fila is None:
            return None
        return fila[0], fila[1], fila[2]

    def listar_factores(
        self,
        *,
        calificacion_ids: list[UUID],
    ) -> dict[UUID, list[FactoresMensuales]]:
        """Obtiene factores sólo para IDs previamente acotados por tenant."""
        if not calificacion_ids:
            return {}

        filas = self.session.scalars(
            select(FactoresMensuales)
            .where(FactoresMensuales.calificacion_id.in_(calificacion_ids))
            .order_by(FactoresMensuales.creado_el.asc(), FactoresMensuales.id.asc())
        ).all()

        resultado: dict[UUID, list[FactoresMensuales]] = {}
        for factor in filas:
            resultado.setdefault(factor.calificacion_id, []).append(factor)
        return resultado
