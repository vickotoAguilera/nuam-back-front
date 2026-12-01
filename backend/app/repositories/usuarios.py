"""Acceso a datos para usuarios (core.usuarios) con aislamiento por corredora."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.core import Usuario
from app.repositories.base import RepositorioBase


class UsuarioRepositorio(RepositorioBase[Usuario]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Usuario)

    def obtener_por_correo(self, correo: str) -> Usuario | None:
        consulta = select(Usuario).where(Usuario.correo == correo.strip().casefold())
        return self.ejecutar_primero(consulta)

    def obtener_de_corredora(self, identificador: UUID, corredora_id: UUID) -> Usuario | None:
        consulta = select(Usuario).where(
            Usuario.id == identificador,
            Usuario.corredora_id == corredora_id,
        )
        return self.ejecutar_primero(consulta)

    def listar_por_corredora(
        self,
        corredora_id: UUID,
        *,
        solo_activos: bool = True,
        limite: int = 100,
        desplazamiento: int = 0,
    ) -> list[Usuario]:
        consulta = select(Usuario).where(Usuario.corredora_id == corredora_id)
        if solo_activos:
            consulta = consulta.where(Usuario.activo.is_(True))
        consulta = consulta.order_by(Usuario.nombre_completo.asc()).limit(limite).offset(desplazamiento)
        return self.ejecutar_todos(consulta)

    def crear(
        self,
        *,
        corredora_id: UUID,
        rol_id: int,
        nombre_completo: str,
        correo: str,
        hash_password: str,
    ) -> Usuario:
        entidad = Usuario(
            corredora_id=corredora_id,
            rol_id=rol_id,
            nombre_completo=nombre_completo.strip(),
            correo=correo.strip().casefold(),
            hash_password=hash_password,
        )
        return self.agregar(entidad)

    def actualizar_perfil(
        self,
        identificador: UUID,
        corredora_id: UUID,
        *,
        nombre_completo: str | None = None,
        correo: str | None = None,
    ) -> Usuario | None:
        entidad = self.obtener_de_corredora(identificador, corredora_id)
        if entidad is None:
            return None
        if nombre_completo is not None:
            entidad.nombre_completo = nombre_completo.strip()
        if correo is not None:
            entidad.correo = correo.strip().casefold()
        self.session.flush()
        return entidad

    def cambiar_rol(self, identificador: UUID, corredora_id: UUID, rol_id: int) -> Usuario | None:
        entidad = self.obtener_de_corredora(identificador, corredora_id)
        if entidad is None:
            return None
        entidad.rol_id = rol_id
        self.session.flush()
        return entidad

    def cambiar_estado(self, identificador: UUID, corredora_id: UUID, activo: bool) -> Usuario | None:
        entidad = self.obtener_de_corredora(identificador, corredora_id)
        if entidad is None:
            return None
        entidad.activo = activo
        self.session.flush()
        return entidad

    def actualizar_hash_password(self, identificador: UUID, hash_password: str) -> Usuario | None:
        entidad = self.obtener_por_id(identificador)
        if entidad is None:
            return None
        entidad.hash_password = hash_password
        self.session.flush()
        return entidad

    def registrar_acceso(self, identificador: UUID, momento: datetime | None = None) -> Usuario | None:
        entidad = self.obtener_por_id(identificador)
        if entidad is None:
            return None
        fecha = momento or datetime.now(timezone.utc)
        if fecha.tzinfo is None or fecha.utcoffset() is None:
            raise ValueError("La fecha de último acceso debe incluir zona horaria.")
        entidad.ultimo_acceso = fecha
        self.session.flush()
        return entidad
