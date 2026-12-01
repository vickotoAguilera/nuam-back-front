"""Acceso a datos para instrumentos (core.instrumentos)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.core import Instrumento
from app.repositories.base import RepositorioBase


class InstrumentoRepositorio(RepositorioBase[Instrumento]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Instrumento)

    def obtener_por_nemo(self, nemo: str) -> Instrumento | None:
        consulta = select(Instrumento).where(Instrumento.nemo == nemo.strip().upper())
        return self.ejecutar_primero(consulta)

    def listar(
        self,
        *,
        mercado: str | None = None,
        busqueda: str | None = None,
        solo_activos: bool = True,
        limite: int = 100,
        desplazamiento: int = 0,
    ) -> list[Instrumento]:
        consulta = select(Instrumento)
        if solo_activos:
            consulta = consulta.where(Instrumento.activo.is_(True))
        if mercado:
            consulta = consulta.where(Instrumento.mercado == mercado.strip().upper())
        if busqueda:
            termino = f"%{busqueda.strip()}%"
            consulta = consulta.where(
                Instrumento.nemo.ilike(termino)
                | Instrumento.razon_social_emisor.ilike(termino)
            )
        consulta = consulta.order_by(Instrumento.nemo.asc()).limit(limite).offset(desplazamiento)
        return self.ejecutar_todos(consulta)

    def crear(
        self,
        *,
        nemo: str,
        razon_social_emisor: str,
        rut_emisor: str,
        tipo_sociedad: str,
        mercado: str = "ACN",
    ) -> Instrumento:
        entidad = Instrumento(
            nemo=nemo.strip().upper(),
            razon_social_emisor=razon_social_emisor.strip(),
            rut_emisor=rut_emisor.strip(),
            tipo_sociedad=tipo_sociedad.strip().upper(),
            mercado=mercado.strip().upper(),
        )
        return self.agregar(entidad)

    def cambiar_estado(self, identificador: int, activo: bool) -> Instrumento | None:
        entidad = self.obtener_por_id(identificador)
        if entidad is None:
            return None
        entidad.activo = activo
        self.session.flush()
        return entidad
