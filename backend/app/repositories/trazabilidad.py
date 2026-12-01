"""Repositorio de consulta e inserción para la auditoría inmutable."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auditoria import Trazabilidad
from app.repositories.base import RepositorioBase


class TrazabilidadRepositorio(RepositorioBase[Trazabilidad]):
    """Permite insertar y consultar eventos; nunca actualizarlos o borrarlos."""

    OPERACIONES_PERMITIDAS = frozenset({"INSERT", "UPDATE", "DELETE"})

    def __init__(self, session: Session) -> None:
        super().__init__(session, Trazabilidad)

    def listar_por_corredora(
        self,
        corredora_id: UUID,
        *,
        usuario_id: UUID | None = None,
        tabla_afectada: str | None = None,
        operacion: str | None = None,
        fecha_desde: datetime | None = None,
        fecha_hasta: datetime | None = None,
        limite: int = 100,
        desplazamiento: int = 0,
    ) -> list[Trazabilidad]:
        if not 1 <= limite <= 500:
            raise ValueError("El límite debe estar entre 1 y 500.")
        if desplazamiento < 0:
            raise ValueError("El desplazamiento no puede ser negativo.")
        self._validar_rango_fechas(fecha_desde, fecha_hasta)

        consulta = select(Trazabilidad).where(
            Trazabilidad.corredora_id == corredora_id
        )
        if usuario_id is not None:
            consulta = consulta.where(Trazabilidad.usuario_id == usuario_id)
        if tabla_afectada is not None:
            nombre_tabla = tabla_afectada.strip()
            if not nombre_tabla:
                raise ValueError("La tabla afectada no puede estar vacía.")
            consulta = consulta.where(Trazabilidad.tabla_afectada == nombre_tabla)
        if operacion is not None:
            operacion = operacion.strip().upper()
            self._validar_operacion(operacion)
            consulta = consulta.where(Trazabilidad.operacion == operacion)
        if fecha_desde is not None:
            consulta = consulta.where(Trazabilidad.fecha_evento >= fecha_desde)
        if fecha_hasta is not None:
            consulta = consulta.where(Trazabilidad.fecha_evento <= fecha_hasta)

        consulta = (
            consulta.order_by(Trazabilidad.fecha_evento.desc(), Trazabilidad.id.desc())
            .limit(limite)
            .offset(desplazamiento)
        )
        return self.ejecutar_todos(consulta)

    def listar_por_registro(
        self,
        *,
        corredora_id: UUID,
        tabla_afectada: str,
        registro_id: UUID,
        limite: int = 100,
    ) -> list[Trazabilidad]:
        if not 1 <= limite <= 500:
            raise ValueError("El límite debe estar entre 1 y 500.")
        nombre_tabla = tabla_afectada.strip()
        if not nombre_tabla:
            raise ValueError("La tabla afectada es obligatoria.")
        consulta = (
            select(Trazabilidad)
            .where(
                Trazabilidad.corredora_id == corredora_id,
                Trazabilidad.tabla_afectada == nombre_tabla,
                Trazabilidad.registro_id == registro_id,
            )
            .order_by(Trazabilidad.fecha_evento.desc(), Trazabilidad.id.desc())
            .limit(limite)
        )
        return self.ejecutar_todos(consulta)

    def registrar(
        self,
        *,
        corredora_id: UUID,
        usuario_id: UUID | None,
        tabla_afectada: str,
        registro_id: UUID,
        operacion: str,
        direccion_ip: str,
        valor_anterior: dict[str, Any] | None = None,
        valor_nuevo: dict[str, Any] | None = None,
        user_agent: str | None = None,
    ) -> Trazabilidad:
        operacion = operacion.strip().upper()
        self._validar_operacion(operacion)
        nombre_tabla = tabla_afectada.strip()
        ip = direccion_ip.strip()
        if not nombre_tabla:
            raise ValueError("La tabla afectada es obligatoria.")
        if len(nombre_tabla) > 60:
            raise ValueError("El nombre de tabla supera los 60 caracteres.")
        if not ip or len(ip) > 45:
            raise ValueError("La dirección IP es obligatoria y no puede superar 45 caracteres.")
        if user_agent is not None and len(user_agent) > 100000:
            raise ValueError("El agente de usuario supera el tamaño permitido.")

        entidad = Trazabilidad(
            corredora_id=corredora_id,
            usuario_id=usuario_id,
            tabla_afectada=nombre_tabla,
            registro_id=registro_id,
            operacion=operacion,
            direccion_ip=ip,
            valor_anterior=valor_anterior,
            valor_nuevo=valor_nuevo,
            user_agent=user_agent,
        )
        return self.agregar(entidad)

    @classmethod
    def _validar_operacion(cls, operacion: str) -> None:
        if operacion not in cls.OPERACIONES_PERMITIDAS:
            raise ValueError(f"Operación de auditoría no permitida: {operacion}")

    @staticmethod
    def _validar_rango_fechas(
        fecha_desde: datetime | None, fecha_hasta: datetime | None
    ) -> None:
        if fecha_desde is not None and fecha_hasta is not None:
            if fecha_desde.tzinfo is None or fecha_hasta.tzinfo is None:
                raise ValueError("Las fechas deben incluir zona horaria.")
            if fecha_desde > fecha_hasta:
                raise ValueError("La fecha inicial no puede ser posterior a la final.")
