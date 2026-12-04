
"""Crea una segunda corredora y un usuario para probar aislamiento multiempresa.

No crea ni modifica tablas. No modifica registros existentes.
Ejecutar desde backend/:
    python -m app.scripts.crear_segunda_corredora_prueba
"""

from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.database import get_session_factory
from app.core.security import hash_password
from app.models.core import Corredora, Rol, Usuario


CODIGO_CORREDORA = "TEST02"
RAZON_SOCIAL = "Corredora de Prueba Aislamiento SpA"
RUT_CORREDORA = "99999999-9"  # Identificador ficticio, sólo para desarrollo.
CORREO_USUARIO = "aislamiento.nuam@example.com"
NOMBRE_USUARIO = "Usuario Prueba Aislamiento"
NOMBRE_ROL = "ADMINISTRADOR"


def solicitar_password() -> str:
    password = getpass("Contraseña para el usuario de prueba: ")
    confirmacion = getpass("Confirma la contraseña: ")

    if password != confirmacion:
        raise ValueError("Las contraseñas no coinciden.")

    if len(password) < 12 or len(password) > 128:
        raise ValueError("La contraseña debe tener entre 12 y 128 caracteres.")

    return password


def ejecutar() -> None:
    print("CREACIÓN DE SEGUNDA CORREDORA PARA PRUEBAS")
    print("------------------------------------------")
    print(f"Código: {CODIGO_CORREDORA}")
    print(f"Correo: {CORREO_USUARIO}")
    print(f"Rol requerido: {NOMBRE_ROL}")
    print()
    print("Esta operación sólo insertará una corredora y un usuario.")
    print("No modificará el esquema ni los registros existentes.")

    confirmacion = input(
        "\nEscribe CREAR SEGUNDA CORREDORA para continuar: "
    ).strip()

    if confirmacion != "CREAR SEGUNDA CORREDORA":
        print("Operación cancelada.")
        return

    password = solicitar_password()
    password_hash = hash_password(password)
    password = ""

    SessionFactory = get_session_factory()

    try:
        with SessionFactory() as db:
            with db.begin():
                corredora_existente = db.scalar(
                    select(Corredora).where(
                        Corredora.codigo_corredora == CODIGO_CORREDORA
                    )
                )
                usuario_existente = db.scalar(
                    select(Usuario).where(
                        Usuario.correo == CORREO_USUARIO
                    )
                )

                if corredora_existente is not None:
                    raise ValueError(
                        f"Ya existe la corredora {CODIGO_CORREDORA}. "
                        "No se modificó."
                    )

                if usuario_existente is not None:
                    raise ValueError(
                        f"Ya existe el usuario {CORREO_USUARIO}. "
                        "No se modificó."
                    )

                rol = db.scalar(
                    select(Rol).where(
                        Rol.nombre == NOMBRE_ROL,
                        Rol.activo.is_(True),
                    )
                )

                if rol is None:
                    raise ValueError(
                        f"No existe un rol activo llamado {NOMBRE_ROL}. "
                        "No se insertó ningún registro."
                    )

                corredora = Corredora(
                    codigo_corredora=CODIGO_CORREDORA,
                    razon_social=RAZON_SOCIAL,
                    rut=RUT_CORREDORA,
                    pais="CHL",
                    activo=True,
                )
                db.add(corredora)
                db.flush()

                usuario = Usuario(
                    corredora_id=corredora.id,
                    rol_id=rol.id,
                    nombre_completo=NOMBRE_USUARIO,
                    correo=CORREO_USUARIO,
                    hash_password=password_hash,
                    mfa_habilitado=False,
                    activo=True,
                )
                db.add(usuario)
                db.flush()

                resultado = {
                    "corredora_id": str(corredora.id),
                    "usuario_id": str(usuario.id),
                    "rol": rol.nombre,
                    "correo": usuario.correo,
                }

        print("\nCREACIÓN EXITOSA")
        for campo, valor in resultado.items():
            print(f"{campo}: {valor}")

        print("\nLa contraseña no se muestra ni se almacena en texto plano.")
        print("No se modificó el esquema de PostgreSQL.")

    except (ValueError, IntegrityError, SQLAlchemyError, RuntimeError) as exc:
        print(f"\nOPERACIÓN NO COMPLETADA: {exc}")
        print("Comprueba el mensaje antes de volver a ejecutar el script.")


if __name__ == "__main__":
    ejecutar()
