"""Modelos ORM del esquema `core`, alineados con el DDL PostgreSQL."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CHAR, CheckConstraint, DateTime, ForeignKey, Integer, String, Text, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Corredora(Base):
    __tablename__ = "corredoras"
    __table_args__ = {"schema": "core"}

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    codigo_corredora: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    razon_social: Mapped[str] = mapped_column(String(150), nullable=False)
    rut: Mapped[str] = mapped_column(String(12), nullable=False, unique=True)
    pais: Mapped[str] = mapped_column(String(3), nullable=False, server_default=text("'CHL'"))
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))
    creado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())
    actualizado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())


class Rol(Base):
    __tablename__ = "roles"
    __table_args__ = {"schema": "core"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = {"schema": "core"}

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    corredora_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("core.corredoras.id", ondelete="RESTRICT"), nullable=False)
    rol_id: Mapped[int] = mapped_column(Integer, ForeignKey("core.roles.id", ondelete="RESTRICT"), nullable=False)
    nombre_completo: Mapped[str] = mapped_column(String(120), nullable=False)
    correo: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    hash_password: Mapped[str] = mapped_column(String(255), nullable=False)
    mfa_habilitado: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("FALSE"))
    mfa_secreto: Mapped[str | None] = mapped_column(String(100), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))
    ultimo_acceso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    creado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())


class Instrumento(Base):
    __tablename__ = "instrumentos"
    __table_args__ = (
        CheckConstraint("tipo_sociedad IN ('A', 'C')", name="instrumentos_tipo_sociedad_check"),
        {"schema": "core"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nemo: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    razon_social_emisor: Mapped[str] = mapped_column(String(150), nullable=False)
    rut_emisor: Mapped[str] = mapped_column(String(12), nullable=False)
    mercado: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'ACN'"))
    tipo_sociedad: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))
    creado_el: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())
