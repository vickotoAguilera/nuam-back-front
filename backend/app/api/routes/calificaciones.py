"""Endpoints de consulta del mantenedor de calificaciones tributarias."""

from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.database import get_db
from app.repositories.calificaciones_consulta import (
    CalificacionesConsultaRepositorio,
)
from app.schemas.calificaciones import (
    CalificacionListadoResponse,
    CalificacionManualCreate,
    CalificacionPaginadaResponse,
)
from app.schemas.calculos import FactoresResponse
from app.services.autenticacion import UsuarioContexto
from app.services.calificaciones import (
    CalificacionesService,
    CalificacionDuplicadaError,
    ContextoAuditoriaIncompletoError,
    EventoNoEncontradoError,
    InstrumentoInactivoError,
)

router = APIRouter(
    prefix="/calificaciones",
    tags=["Calificaciones tributarias"],
)


def _serializar_calificacion(
    calificacion,
    evento,
    instrumento,
    factores,
) -> CalificacionListadoResponse:
    """Construye el contrato de salida sin depender de relaciones ORM implícitas."""
    return CalificacionListadoResponse.model_validate(
        {
            "id": calificacion.id,
            "tipo_certificado": calificacion.tipo_certificado,
            "origen_datos": calificacion.origen_datos,
            "estado": calificacion.estado,
            "creado_el": calificacion.creado_el,
            "actualizado_el": calificacion.actualizado_el,
            "evento": {
                "ejercicio_tributario": evento.ejercicio_tributario,
                "secuencia_evento": evento.secuencia_evento,
                "numero_dividendo": evento.numero_dividendo,
                "fecha_pago": evento.fecha_pago,
                "descripcion_evento": evento.descripcion_evento,
                "valor_historico": evento.valor_historico,
                "instrumento": {
                    "nemo": instrumento.nemo,
                    "razon_social_emisor": instrumento.razon_social_emisor,
                    "mercado": instrumento.mercado,
                },
            },
            "factores": [
                FactoresResponse.model_validate(factor)
                for factor in factores
            ],
        }
    )

@router.post(
    "/",
    response_model=CalificacionListadoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar una calificación tributaria manual",
)
def crear_calificacion_manual(
    datos: CalificacionManualCreate,
    request: Request,
    contexto: UsuarioContexto = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Registra una calificación y sus factores para la corredora autenticada.

    La corredora y el usuario se obtienen exclusivamente del contexto
    autenticado. El origen y el estado son determinados por el servicio.
    """

    direccion_ip = (
        request.client.host
        if request.client is not None
        else None
    )
    user_agent = request.headers.get("user-agent")

    servicio = CalificacionesService(db)

    try:
        (
            calificacion,
            evento,
            instrumento,
            factores,
        ) = servicio.crear_manual(
            datos=datos,
            corredora_id=contexto.usuario.corredora_id,
            usuario_id=contexto.usuario.id,
            direccion_ip=direccion_ip,
            user_agent=user_agent,
        )

        return _serializar_calificacion(
            calificacion,
            evento,
            instrumento,
            [factores],
        )

    except EventoNoEncontradoError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El evento indicado no existe.",
        ) from None

    except InstrumentoInactivoError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El instrumento asociado al evento está inactivo.",
        ) from None

    except CalificacionDuplicadaError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una calificación de este tipo para el evento.",
        ) from None

    except ContextoAuditoriaIncompletoError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No fue posible obtener los datos necesarios para registrar la auditoría.",
        ) from None

    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No fue posible registrar la calificación.",
        ) from None

@router.get(
    "/",
    response_model=CalificacionPaginadaResponse,
    summary="Listar calificaciones de la corredora autenticada",
)
def listar_calificaciones(
    mercado: str | None = Query(default=None, min_length=1, max_length=10),
    origen_datos: str | None = Query(
        default=None,
        pattern="^(CARGA_MASIVA_CSV|INGRESO_MANUAL|API_REST)$",
    ),
    ejercicio_tributario: int | None = Query(default=None, ge=2000, le=2100),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    contexto: UsuarioContexto = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista calificaciones sin aceptar corredora_id desde el cliente."""
    filtros = {
        "corredora_id": contexto.usuario.corredora_id,
        "mercado": mercado.strip().upper() if mercado else None,
        "origen_datos": origen_datos,
        "ejercicio_tributario": ejercicio_tributario,
        "limite": limit,
        "desplazamiento": offset,
    }

    try:
        repositorio = CalificacionesConsultaRepositorio(db)
        filas, total = repositorio.listar(
            corredora_id=filtros["corredora_id"],
            mercado=filtros["mercado"],
            origen_datos=filtros["origen_datos"],
            ejercicio_tributario=filtros["ejercicio_tributario"],
            limite=filtros["limite"],
            desplazamiento=filtros["desplazamiento"],
        )
        factores_por_calificacion = repositorio.listar_factores(
            calificacion_ids=[fila[0].id for fila in filas]
        )

        items = [
            _serializar_calificacion(
                calificacion,
                evento,
                instrumento,
                factores_por_calificacion.get(calificacion.id, []),
            )
            for calificacion, evento, instrumento in filas
        ]
        return CalificacionPaginadaResponse(
            items=items,
            total=total,
            limit=limit,
            offset=offset,
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No fue posible consultar las calificaciones.",
        ) from None


@router.get(
    "/{calificacion_id}",
    response_model=CalificacionListadoResponse,
    summary="Consultar detalle de una calificación",
)
def buscar_calificacion(
    calificacion_id: UUID,
    contexto: UsuarioContexto = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Obtiene una calificación sólo si pertenece a la corredora autenticada."""
    try:
        repositorio = CalificacionesConsultaRepositorio(db)
        fila = repositorio.obtener_por_id(
            calificacion_id=calificacion_id,
            corredora_id=contexto.usuario.corredora_id,
        )
        if fila is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Calificación no encontrada.",
            )

        calificacion, evento, instrumento = fila
        factores = repositorio.listar_factores(
            calificacion_ids=[calificacion.id]
        ).get(calificacion.id, [])

        return _serializar_calificacion(
            calificacion,
            evento,
            instrumento,
            factores,
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No fue posible consultar la calificación.",
        ) from None
