"""Repositorio de acceso a datos para calificaciones tributarias."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tributario import CalificacionCabecera
from app.repositories.base import RepositorioBase


class CalificacionRepositorio(RepositorioBase[CalificacionCabecera]):
    """Gestiona calificaciones con aislamiento obligatorio por corredora."""

    ESTADOS_PERMITIDOS = frozenset({"BORRADOR", "ACTIVA", "OBSOLETA", "ANULADA"})
    TIPOS_CERTIFICADO = frozenset({"CERT_70", "CERT_44"})
    ORIGENES_PERMITIDOS = frozenset({"CARGA_MASIVA_CSV", "INGRESO_MANUAL", "API_REST"})

    def __init__(self, session: Session) -> None:
        super().__init__(session, CalificacionCabecera)

    def obtener_por_id_y_corredora(
        self, calificacion_id: UUID, corredora_id: UUID
    ) -> CalificacionCabecera | None:
        consulta = select(CalificacionCabecera).where(
            CalificacionCabecera.id == calificacion_id,
            CalificacionCabecera.corredora_id == corredora_id,
        )
        return self.ejecutar_primero(consulta)

    def obtener_por_evento_y_tipo(
        self, corredora_id: UUID, evento_id: UUID, tipo_certificado: str
    ) -> CalificacionCabecera | None:
        tipo = tipo_certificado.strip().upper()
        self._validar_tipo(tipo)
        consulta = select(CalificacionCabecera).where(
            CalificacionCabecera.corredora_id == corredora_id,
            CalificacionCabecera.evento_id == evento_id,
            CalificacionCabecera.tipo_certificado == tipo,
        )
        return self.ejecutar_primero(consulta)

    def listar(
        self,
        *,
        corredora_id: UUID,
        evento_id: UUID | None = None,
        tipo_certificado: str | None = None,
        estado: str | None = None,
        origen_datos: str | None = None,
        limite: int = 100,
        desplazamiento: int = 0,
    ) -> list[CalificacionCabecera]:
        if not 1 <= limite <= 500:
            raise ValueError("El límite debe estar entre 1 y 500.")
        if desplazamiento < 0:
            raise ValueError("El desplazamiento no puede ser negativo.")

        consulta = select(CalificacionCabecera).where(
            CalificacionCabecera.corredora_id == corredora_id
        )
        if evento_id is not None:
            consulta = consulta.where(CalificacionCabecera.evento_id == evento_id)
        if tipo_certificado is not None:
            tipo = tipo_certificado.strip().upper()
            self._validar_tipo(tipo)
            consulta = consulta.where(CalificacionCabecera.tipo_certificado == tipo)
        if estado is not None:
            estado_normalizado = estado.strip().upper()
            self._validar_estado(estado_normalizado)
            consulta = consulta.where(CalificacionCabecera.estado == estado_normalizado)
        if origen_datos is not None:
            origen = origen_datos.strip().upper()
            self._validar_origen(origen)
            consulta = consulta.where(CalificacionCabecera.origen_datos == origen)

        consulta = (
            consulta.order_by(CalificacionCabecera.creado_el.desc())
            .limit(limite)
            .offset(desplazamiento)
        )
        return self.ejecutar_todos(consulta)

    def crear(
        self,
        *,
        corredora_id: UUID,
        evento_id: UUID,
        tipo_certificado: str,
        origen_datos: str,
        usuario_registro_id: UUID,
        estado: str = "ACTIVA",
    ) -> CalificacionCabecera:
        tipo = tipo_certificado.strip().upper()
        origen = origen_datos.strip().upper()
        estado_normalizado = estado.strip().upper()
        self._validar_tipo(tipo)
        self._validar_origen(origen)
        self._validar_estado(estado_normalizado)
        entidad = CalificacionCabecera(
            corredora_id=corredora_id,
            evento_id=evento_id,
            tipo_certificado=tipo,
            origen_datos=origen,
            usuario_registro_id=usuario_registro_id,
            estado=estado_normalizado,
        )
        return self.agregar(entidad)

    def cambiar_estado(
        self, calificacion_id: UUID, corredora_id: UUID, nuevo_estado: str
    ) -> CalificacionCabecera | None:
        estado = nuevo_estado.strip().upper()
        self._validar_estado(estado)
        entidad = self.obtener_por_id_y_corredora(calificacion_id, corredora_id)
        if entidad is None:
            return None
        entidad.estado = estado
        self.session.flush()
        return entidad

    @classmethod
    def _validar_tipo(cls, tipo: str) -> None:
        if tipo not in cls.TIPOS_CERTIFICADO:
            raise ValueError(f"Tipo de certificado no permitido: {tipo}")

    @classmethod
    def _validar_estado(cls, estado: str) -> None:
        if estado not in cls.ESTADOS_PERMITIDOS:
            raise ValueError(f"Estado de calificación no permitido: {estado}")

    @classmethod
    def _validar_origen(cls, origen: str) -> None:
        if origen not in cls.ORIGENES_PERMITIDOS:
            raise ValueError(f"Origen de datos no permitido: {origen}")
