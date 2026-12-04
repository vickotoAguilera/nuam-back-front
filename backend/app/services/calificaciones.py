
"""Servicios de negocio para el mantenedor de calificaciones tributarias."""

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.core import Instrumento
from app.models.tributario import (
    CalificacionCabecera,
    EventoCapital,
    FactoresMensuales,
)
from app.repositories.calificacion import CalificacionRepositorio
from app.repositories.evento_capital import EventoCapitalRepositorio
from app.repositories.factores import FactoresRepositorio
from app.repositories.trazabilidad import TrazabilidadRepositorio
from app.schemas.calificaciones import CalificacionManualCreate


class EventoNoEncontradoError(Exception):
    """El evento solicitado no existe."""


class InstrumentoInactivoError(Exception):
    """El instrumento asociado al evento está inactivo."""


class CalificacionDuplicadaError(Exception):
    """Ya existe una calificación del mismo tipo para la corredora."""


class ContextoAuditoriaIncompletoError(Exception):
    """Faltan datos necesarios para registrar la auditoría."""


class CalificacionesService:
    """Coordina la creación transaccional de calificaciones."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.calificaciones = CalificacionRepositorio(session)
        self.eventos = EventoCapitalRepositorio(session)
        self.factores = FactoresRepositorio(session)
        self.trazabilidad = TrazabilidadRepositorio(session)

    def crear_manual(
        self,
        *,
        datos: CalificacionManualCreate,
        corredora_id: UUID,
        usuario_id: UUID,
        direccion_ip: str | None,
        user_agent: str | None = None,
    ) -> tuple[
        CalificacionCabecera,
        EventoCapital,
        Instrumento,
        FactoresMensuales,
    ]:
        """
        Registra una calificación manual, sus factores y su trazabilidad.

        Todas las inserciones pertenecen a una única transacción.
        """

        try:
            # 1. Validar los datos obligatorios de auditoría.
            if not direccion_ip or not direccion_ip.strip():
                raise ContextoAuditoriaIncompletoError(
                    "No se dispone de una dirección IP para registrar la operación."
                )

            # 2. Recuperar el evento y su instrumento.
            resultado = self.eventos.obtener_con_instrumento(
                datos.evento_id
            )

            if resultado is None:
                raise EventoNoEncontradoError(
                    "El evento indicado no existe."
                )

            evento, instrumento = resultado

            # 3. Comprobar que el instrumento esté activo.
            if not instrumento.activo:
                raise InstrumentoInactivoError(
                    "El instrumento asociado al evento está inactivo."
                )

            # 4. Comprobar duplicidad dentro de la corredora.
            existente = self.calificaciones.obtener_por_evento_y_tipo(
                corredora_id=corredora_id,
                evento_id=datos.evento_id,
                tipo_certificado=datos.tipo_certificado,
            )

            if existente is not None:
                raise CalificacionDuplicadaError(
                    "Ya existe una calificación de este tipo para el evento."
                )

            # 5. Crear la cabecera.
            calificacion = self.calificaciones.crear(
                corredora_id=corredora_id,
                evento_id=datos.evento_id,
                tipo_certificado=datos.tipo_certificado,
                origen_datos="INGRESO_MANUAL",
                usuario_registro_id=usuario_id,
                estado="ACTIVA",
            )

            # 6. Crear los factores F08-F37.
            valores_factores = datos.factores.model_dump(mode="python")

            factores = self.factores.crear(
                calificacion_id=calificacion.id,
                corredora_id=corredora_id,
                valores=valores_factores,
            )

            # 7. Recuperar los valores generados por PostgreSQL.
            self.session.refresh(calificacion)
            self.session.refresh(factores)

            # 8. Registrar la inserción de la cabecera.
            self.trazabilidad.registrar(
                corredora_id=corredora_id,
                usuario_id=usuario_id,
                tabla_afectada="tributario.calificaciones_cabecera",
                registro_id=calificacion.id,
                operacion="INSERT",
                direccion_ip=direccion_ip,
                valor_nuevo={
                    "id": str(calificacion.id),
                    "corredora_id": str(calificacion.corredora_id),
                    "evento_id": str(calificacion.evento_id),
                    "tipo_certificado": calificacion.tipo_certificado,
                    "origen_datos": calificacion.origen_datos,
                    "estado": calificacion.estado,
                    "usuario_registro_id": str(
                        calificacion.usuario_registro_id
                    ),
                },
                user_agent=user_agent,
            )

            # 9. Registrar la inserción de los factores.
            self.trazabilidad.registrar(
                corredora_id=corredora_id,
                usuario_id=usuario_id,
                tabla_afectada="tributario.factores_mensuales",
                registro_id=factores.id,
                operacion="INSERT",
                direccion_ip=direccion_ip,
                valor_nuevo={
                    "id": str(factores.id),
                    "calificacion_id": str(factores.calificacion_id),
                    **{
                        campo: str(getattr(factores, campo))
                        for campo in sorted(
                            FactoresRepositorio.CAMPOS_FACTORES
                        )
                    },
                },
                user_agent=user_agent,
            )

            # 10. Confirmar cabecera, factores y auditoría.
            self.session.commit()

            return (
                calificacion,
                evento,
                instrumento,
                factores,
            )

        except (
            EventoNoEncontradoError,
            InstrumentoInactivoError,
            CalificacionDuplicadaError,
            ContextoAuditoriaIncompletoError,
        ):
            self.session.rollback()
            raise

        except IntegrityError as exc:
            self.session.rollback()

            diagnostico = getattr(exc.orig, "diag", None)
            nombre_restriccion = getattr(
                diagnostico,
                "constraint_name",
                None,
            )

            if nombre_restriccion == "uq_calificacion":
                raise CalificacionDuplicadaError(
                    "Ya existe una calificación de este tipo para el evento."
                ) from exc

            raise

        except Exception:
            self.session.rollback()
            raise
