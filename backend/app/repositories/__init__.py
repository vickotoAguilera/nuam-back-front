"""Repositorios de acceso a datos del backend nuam."""

from app.repositories.base import RepositorioBase
from app.repositories.calificacion import CalificacionRepositorio
from app.repositories.corredoras import CorredoraRepositorio
from app.repositories.evento_capital import EventoCapitalRepositorio
from app.repositories.factores import FactoresRepositorio
from app.repositories.instrumentos import InstrumentoRepositorio
from app.repositories.lotes_carga import LoteCargaRepositorio
from app.repositories.roles import RolRepositorio
from app.repositories.trazabilidad import TrazabilidadRepositorio
from app.repositories.usuarios import UsuarioRepositorio

__all__ = [
    "RepositorioBase",
    "CorredoraRepositorio",
    "InstrumentoRepositorio",
    "RolRepositorio",
    "UsuarioRepositorio",
    "EventoCapitalRepositorio",
    "CalificacionRepositorio",
    "FactoresRepositorio",
    "LoteCargaRepositorio",
    "TrazabilidadRepositorio",
]
