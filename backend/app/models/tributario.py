"""Modelos ORM del esquema `tributario`, alineados con el DDL PostgreSQL."""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EventoCapital(Base):
    __tablename__ = "eventos_capital"
    __table_args__ = (
        CheckConstraint("ejercicio_tributario BETWEEN 2000 AND 2100", name="eventos_capital_ejercicio_tributario_check"),
        UniqueConstraint("instrumento_id", "ejercicio_tributario", "secuencia_evento", "fecha_pago", name="uq_evento"),
        Index("idx_eventos_ejercicio", "ejercicio_tributario", "fecha_pago"),
        {"schema": "tributario"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    instrumento_id: Mapped[int] = mapped_column(Integer, ForeignKey("core.instrumentos.id", ondelete="RESTRICT"), nullable=False)
    ejercicio_tributario: Mapped[int] = mapped_column(Integer, nullable=False)
    secuencia_evento: Mapped[int] = mapped_column(Integer, nullable=False)
    numero_dividendo: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fecha_pago: Mapped[date] = mapped_column(Date, nullable=False)
    descripcion_evento: Mapped[str | None] = mapped_column(String(150), nullable=True)
    valor_historico: Mapped[Decimal | None] = mapped_column(Numeric(16, 4), nullable=True, server_default=text("0"))
    creado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())


class CalificacionCabecera(Base):
    __tablename__ = "calificaciones_cabecera"
    __table_args__ = (
        CheckConstraint("tipo_certificado IN ('CERT_70', 'CERT_44')", name="calificaciones_cabecera_tipo_certificado_check"),
        CheckConstraint("origen_datos IN ('CARGA_MASIVA_CSV', 'INGRESO_MANUAL', 'API_REST')", name="calificaciones_cabecera_origen_datos_check"),
        CheckConstraint("estado IN ('BORRADOR', 'ACTIVA', 'OBSOLETA', 'ANULADA')", name="calificaciones_cabecera_estado_check"),
        UniqueConstraint("corredora_id", "evento_id", "tipo_certificado", name="uq_calificacion"),
        Index("idx_calif_corredora", "corredora_id"),
        Index("idx_calif_evento", "evento_id"),
        {"schema": "tributario"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    corredora_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("core.corredoras.id", ondelete="RESTRICT"), nullable=False)
    evento_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tributario.eventos_capital.id", ondelete="RESTRICT"), nullable=False)
    tipo_certificado: Mapped[str] = mapped_column(String(20), nullable=False)
    origen_datos: Mapped[str] = mapped_column(String(20), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'ACTIVA'"))
    usuario_registro_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("core.usuarios.id"), nullable=False)
    creado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())
    actualizado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())


class FactoresMensuales(Base):
    __tablename__ = "factores_mensuales"
    __table_args__ = (
        CheckConstraint(
            "(factor_08 + factor_09 + factor_10 + factor_11 + factor_12 + factor_13 + "
            "factor_14 + factor_15 + factor_16 + factor_17 + factor_18 + factor_19) <= 1.00000000",
            name="chk_suma_factores_base",
        ),
        Index("idx_factores_calif", "calificacion_id"),
        {"schema": "tributario"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    calificacion_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tributario.calificaciones_cabecera.id", ondelete="CASCADE"), nullable=False)
    creado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())

    factor_08: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_09: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_10: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_11: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_12: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_13: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_14: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_15: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_16: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_17: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_18: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_19: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_20: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_21: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_22: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_23: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_24: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_25: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_26: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_27: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_28: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_29: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_30: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_31: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_32: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_33: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_34: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_35: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_36: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
    factor_37: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False, server_default=text("0.00000000"))
