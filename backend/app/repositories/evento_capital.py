
"""Repositorio de acceso a datos para eventos de capital."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.core import Instrumento
from app.models.tributario import EventoCapital
from app.repositories.base import RepositorioBase


class EventoCapitalRepositorio(RepositorioBase[EventoCapital]):
    """Gestiona las consultas y operaciones de persistencia de eventos."""

    def __init__(self, session: Session) -> None:
        super().__init__(session, EventoCapital)

    def obtener_por_id(self, evento_id: UUID) -> EventoCapital | None:
        """Obtiene un evento mediante su identificador."""
        return self.session.get(EventoCapital, evento_id)

    def obtener_con_instrumento(
        self,
        evento_id: UUID,
    ) -> tuple[EventoCapital, Instrumento] | None:
        """
        Obtiene un evento junto con su instrumento asociado.

        Se utiliza para validar la existencia del evento y comprobar
        el estado del instrumento antes de crear una calificación.
        """
        consulta = (
            select(EventoCapital, Instrumento)
            .join(
                Instrumento,
                Instrumento.id == EventoCapital.instrumento_id,
            )
            .where(EventoCapital.id == evento_id)
        )

        fila = self.session.execute(consulta).one_or_none()

        if fila is None:
            return None

        return fila[0], fila[1]

    def obtener_por_clave_natural(
        self,
        instrumento_id: int,
        ejercicio_tributario: int,
        secuencia_evento: int,
        fecha_pago: date,
    ) -> EventoCapital | None:
        """Busca un evento mediante la combinación UNIQUE definida en el DDL."""
        consulta = select(EventoCapital).where(
            EventoCapital.instrumento_id == instrumento_id,
            EventoCapital.ejercicio_tributario == ejercicio_tributario,
            EventoCapital.secuencia_evento == secuencia_evento,
            EventoCapital.fecha_pago == fecha_pago,
        )
        return self.ejecutar_primero(consulta)

    def listar(
        self,
        *,
        instrumento_id: int | None = None,
        ejercicio_tributario: int | None = None,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        limite: int = 100,
        desplazamiento: int = 0,
    ) -> list[EventoCapital]:
        """Lista eventos con filtros opcionales y paginación."""

        if not 1 <= limite <= 500:
            raise ValueError("El límite debe estar entre 1 y 500.")

        if desplazamiento < 0:
            raise ValueError("El desplazamiento no puede ser negativo.")

        if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
            raise ValueError(
                "La fecha inicial no puede ser posterior a la final."
            )

        consulta = select(EventoCapital)

        if instrumento_id is not None:
            consulta = consulta.where(
                EventoCapital.instrumento_id == instrumento_id
            )

        if ejercicio_tributario is not None:
            consulta = consulta.where(
                EventoCapital.ejercicio_tributario == ejercicio_tributario
            )

        if fecha_desde is not None:
            consulta = consulta.where(
                EventoCapital.fecha_pago >= fecha_desde
            )

        if fecha_hasta is not None:
            consulta = consulta.where(
                EventoCapital.fecha_pago <= fecha_hasta
            )

        consulta = (
            consulta.order_by(
                EventoCapital.fecha_pago.desc(),
                EventoCapital.secuencia_evento.desc(),
            )
            .limit(limite)
            .offset(desplazamiento)
        )

        return self.ejecutar_todos(consulta)

    def crear(
        self,
        *,
        instrumento_id: int,
        ejercicio_tributario: int,
        secuencia_evento: int,
        fecha_pago: date,
        numero_dividendo: int | None = None,
        descripcion_evento: str | None = None,
        valor_historico: Decimal | None = None,
    ) -> EventoCapital:
        """Crea un evento y lo incorpora a la sesión actual."""

        entidad = EventoCapital(
            instrumento_id=instrumento_id,
            ejercicio_tributario=ejercicio_tributario,
            secuencia_evento=secuencia_evento,
            fecha_pago=fecha_pago,
            numero_dividendo=numero_dividendo,
            descripcion_evento=descripcion_evento,
            valor_historico=valor_historico,
        )

        return self.agregar(entidad)
