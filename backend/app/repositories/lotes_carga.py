"""Repositorio de acceso a datos para lotes de carga CSV."""

import re
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auditoria import LoteCarga
from app.repositories.base import RepositorioBase


class LoteCargaRepositorio(RepositorioBase[LoteCarga]):
    """Gestiona lotes de carga y sus resultados de procesamiento."""

    ESTADOS_PERMITIDOS = frozenset({"EN_PROCESO", "EXITOSA", "CON_ERRORES", "FALLIDA"})
    ESTADOS_FINALES = frozenset({"EXITOSA", "CON_ERRORES", "FALLIDA"})

    def __init__(self, session: Session) -> None:
        super().__init__(session, LoteCarga)

    def obtener_por_id_y_corredora(
        self, lote_id: UUID, corredora_id: UUID
    ) -> LoteCarga | None:
        consulta = select(LoteCarga).where(
            LoteCarga.id == lote_id,
            LoteCarga.corredora_id == corredora_id,
        )
        return self.ejecutar_primero(consulta)

    def obtener_por_hash(self, corredora_id: UUID, hash_sha256: str) -> LoteCarga | None:
        hash_normalizado = hash_sha256.strip().lower()
        self._validar_hash(hash_normalizado)
        consulta = (
            select(LoteCarga)
            .where(
                LoteCarga.corredora_id == corredora_id,
                LoteCarga.hash_sha256 == hash_normalizado,
            )
            .order_by(LoteCarga.iniciado_el.desc())
        )
        return self.ejecutar_primero(consulta)

    def listar_por_corredora(
        self,
        corredora_id: UUID,
        *,
        estado: str | None = None,
        fecha_desde: datetime | None = None,
        fecha_hasta: datetime | None = None,
        limite: int = 100,
        desplazamiento: int = 0,
    ) -> list[LoteCarga]:
        if not 1 <= limite <= 500:
            raise ValueError("El límite debe estar entre 1 y 500.")
        if desplazamiento < 0:
            raise ValueError("El desplazamiento no puede ser negativo.")
        self._validar_rango_fechas(fecha_desde, fecha_hasta)

        consulta = select(LoteCarga).where(LoteCarga.corredora_id == corredora_id)
        if estado is not None:
            estado = estado.strip().upper()
            self._validar_estado(estado)
            consulta = consulta.where(LoteCarga.estado == estado)
        if fecha_desde is not None:
            consulta = consulta.where(LoteCarga.iniciado_el >= fecha_desde)
        if fecha_hasta is not None:
            consulta = consulta.where(LoteCarga.iniciado_el <= fecha_hasta)
        consulta = (
            consulta.order_by(LoteCarga.iniciado_el.desc())
            .limit(limite)
            .offset(desplazamiento)
        )
        return self.ejecutar_todos(consulta)

    def crear(
        self,
        *,
        corredora_id: UUID,
        usuario_id: UUID,
        nombre_archivo: str,
        hash_sha256: str,
    ) -> LoteCarga:
        nombre = nombre_archivo.strip()
        if not nombre:
            raise ValueError("El nombre del archivo es obligatorio.")
        if len(nombre) > 150:
            raise ValueError("El nombre del archivo supera los 150 caracteres.")
        hash_normalizado = hash_sha256.strip().lower()
        self._validar_hash(hash_normalizado)
        entidad = LoteCarga(
            corredora_id=corredora_id,
            usuario_id=usuario_id,
            nombre_archivo=nombre,
            hash_sha256=hash_normalizado,
            estado="EN_PROCESO",
        )
        return self.agregar(entidad)

    def actualizar_resultado(
        self,
        lote_id: UUID,
        corredora_id: UUID,
        *,
        total_filas: int,
        filas_procesadas: int,
        filas_actualizadas: int,
        filas_erroneas: int,
        errores_detalle: list | None = None,
    ) -> LoteCarga | None:
        self._validar_contadores(
            total_filas, filas_procesadas, filas_actualizadas, filas_erroneas
        )
        entidad = self.obtener_por_id_y_corredora(lote_id, corredora_id)
        if entidad is None:
            return None
        if entidad.estado != "EN_PROCESO":
            raise ValueError("Solo se pueden actualizar lotes en proceso.")
        entidad.total_filas = total_filas
        entidad.filas_procesadas = filas_procesadas
        entidad.filas_actualizadas = filas_actualizadas
        entidad.filas_erroneas = filas_erroneas
        entidad.errores_detalle = errores_detalle if errores_detalle is not None else []
        self.session.flush()
        return entidad

    def finalizar(
        self,
        lote_id: UUID,
        corredora_id: UUID,
        *,
        estado: str,
        finalizado_el: datetime,
    ) -> LoteCarga | None:
        estado = estado.strip().upper()
        if estado not in self.ESTADOS_FINALES:
            raise ValueError(f"Estado final no permitido: {estado}")
        if finalizado_el.tzinfo is None or finalizado_el.utcoffset() is None:
            raise ValueError("La fecha de finalización debe incluir zona horaria.")
        entidad = self.obtener_por_id_y_corredora(lote_id, corredora_id)
        if entidad is None:
            return None
        if entidad.estado != "EN_PROCESO":
            raise ValueError("El lote ya fue finalizado.")
        entidad.estado = estado
        entidad.finalizado_el = finalizado_el
        self.session.flush()
        return entidad

    @classmethod
    def _validar_estado(cls, estado: str) -> None:
        if estado not in cls.ESTADOS_PERMITIDOS:
            raise ValueError(f"Estado de lote no permitido: {estado}")

    @staticmethod
    def _validar_hash(valor: str) -> None:
        if not re.fullmatch(r"[0-9a-f]{64}", valor):
            raise ValueError("El hash SHA-256 debe contener 64 caracteres hexadecimales.")

    @staticmethod
    def _validar_rango_fechas(
        fecha_desde: datetime | None, fecha_hasta: datetime | None
    ) -> None:
        if fecha_desde is not None and fecha_hasta is not None:
            if fecha_desde.tzinfo is None or fecha_hasta.tzinfo is None:
                raise ValueError("Las fechas deben incluir zona horaria.")
            if fecha_desde > fecha_hasta:
                raise ValueError("La fecha inicial no puede ser posterior a la final.")

    @staticmethod
    def _validar_contadores(
        total_filas: int,
        filas_procesadas: int,
        filas_actualizadas: int,
        filas_erroneas: int,
    ) -> None:
        valores = {
            "total_filas": total_filas,
            "filas_procesadas": filas_procesadas,
            "filas_actualizadas": filas_actualizadas,
            "filas_erroneas": filas_erroneas,
        }
        if any(not isinstance(valor, int) or valor < 0 for valor in valores.values()):
            raise ValueError("Los contadores deben ser enteros no negativos.")
        if filas_procesadas + filas_erroneas > total_filas:
            raise ValueError("Las filas procesadas y erróneas superan el total.")
        if filas_actualizadas > filas_procesadas:
            raise ValueError("Las filas actualizadas superan las procesadas.")
