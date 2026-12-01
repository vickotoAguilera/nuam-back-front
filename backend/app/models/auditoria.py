"""Modelos ORM del esquema `auditoria`, alineados con el DDL PostgreSQL."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class LoteCarga(Base):
    __tablename__ = "lotes_carga"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('EN_PROCESO', 'EXITOSA', 'CON_ERRORES', 'FALLIDA')",
            name="lotes_carga_estado_check",
        ),
        {"schema": "auditoria"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    corredora_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("core.corredoras.id"), nullable=False)
    usuario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("core.usuarios.id"), nullable=False)
    nombre_archivo: Mapped[str] = mapped_column(String(150), nullable=False)
    hash_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    total_filas: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    filas_procesadas: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    filas_actualizadas: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    filas_erroneas: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    estado: Mapped[str] = mapped_column(String(20), nullable=False)
    errores_detalle: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True, server_default=text("'[]'::jsonb"))
    iniciado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())
    finalizado_el: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Trazabilidad(Base):
    __tablename__ = "trazabilidad"
    __table_args__ = (
        CheckConstraint("operacion IN ('INSERT', 'UPDATE', 'DELETE')", name="trazabilidad_operacion_check"),
        Index("idx_trazabilidad_filtro", "corredora_id", "fecha_evento"),
        # La inmutabilidad depende del trigger fn_proteger_auditoria definido en el DDL.
        {"schema": "auditoria"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    corredora_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("core.corredoras.id"), nullable=False)
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("core.usuarios.id"), nullable=True)
    tabla_afectada: Mapped[str] = mapped_column(String(60), nullable=False)
    registro_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    operacion: Mapped[str] = mapped_column(String(10), nullable=False)
    valor_anterior: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    valor_nuevo: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    direccion_ip: Mapped[str] = mapped_column(String(45), nullable=False)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    fecha_evento: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())
