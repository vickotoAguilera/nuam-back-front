"""Base declarativa compartida por todos los modelos ORM."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base común. No crea ni modifica objetos en PostgreSQL."""

    pass
