"""Inicializa datos mínimos de desarrollo para probar autenticación con PostgreSQL.

Uso desde backend/: python -m app.scripts.bootstrap_dev

Este script NO crea ni modifica tablas. Sólo inserta una corredora, un rol
provisional de desarrollo y un usuario administrador. Se niega a ejecutarse
si cualquiera de esas tablas ya contiene registros.
"""

from __future__ import annotations

import getpass
import re
import sys
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

# Importar modelos registra las tablas en el metadata de SQLAlchemy.
from app.models.core import Corredora, Rol, Usuario
from app.core.database import get_session_factory
from app.core.security import hash_password


ROL_DESARROLLO = "ADMINISTRADOR"
DESCRIPCION_ROL = (
    "Rol provisional de desarrollo para validar autenticación y persistencia. "
    "Debe revisarse contra el catálogo oficial de roles antes de producción."
)


def solicitar_texto(etiqueta: str, *, maximo: int) -> str:
    while True:
        valor = input(f"{etiqueta}: ").strip()
        if valor and len(valor) <= maximo:
            return valor
        print(f"Debe ingresar un valor de 1 a {maximo} caracteres.")


def solicitar_correo() -> str:
    patron = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    while True:
        correo = input("Correo del administrador: ").strip().casefold()
        if len(correo) <= 120 and patron.fullmatch(correo):
            return correo
        print("Ingrese un correo válido de hasta 120 caracteres.")


def solicitar_password() -> str:
    while True:
        password = getpass.getpass("Contraseña (mínimo 12 caracteres): ")
        confirmacion = getpass.getpass("Repita la contraseña: ")
        if password != confirmacion:
            print("Las contraseñas no coinciden.")
            continue
        if len(password) < 12 or len(password) > 128 or password.isspace():
            print("La contraseña debe tener entre 12 y 128 caracteres y no ser sólo espacios.")
            continue
        return password


def main() -> int:
    print("\nInicialización de datos locales de desarrollo para nuam")
    print("No se crearán ni modificarán tablas. Se insertarán 3 registros base.\n")

    codigo = solicitar_texto("Código de corredora (máx. 10)", maximo=10).upper()
    razon_social = solicitar_texto("Razón social de prueba (máx. 150)", maximo=150)
    rut = solicitar_texto("RUT de prueba (máx. 12)", maximo=12)
    nombre = solicitar_texto("Nombre completo del administrador (máx. 120)", maximo=120)
    correo = solicitar_correo()
    password = solicitar_password()

    print("\nSe creará una corredora de desarrollo y un usuario asociado.")
    print(f"Corredora: {razon_social} ({codigo})")
    print(f"Administrador: {nombre} <{correo}>")
    print(f"Rol provisional: {ROL_DESARROLLO}")
    confirmacion = input("Para confirmar, escriba CREAR DATOS DE DESARROLLO: ").strip()
    if confirmacion != "CREAR DATOS DE DESARROLLO":
        print("Operación cancelada. No se modificó la base de datos.")
        return 1

    SessionFactory = get_session_factory()
    db = SessionFactory()
    try:
        conteos = {
            "corredoras": db.scalar(select(func.count()).select_from(Corredora)),
            "roles": db.scalar(select(func.count()).select_from(Rol)),
            "usuarios": db.scalar(select(func.count()).select_from(Usuario)),
        }
        if any(conteos.values()):
            print("\nABORTADO: las tablas iniciales no están vacías:")
            for tabla, cantidad in conteos.items():
                print(f"  {tabla}: {cantidad}")
            print("No se insertó ni modificó ningún registro.")
            return 2

        corredora = Corredora(
            codigo_corredora=codigo,
            razon_social=razon_social,
            rut=rut,
            pais="CHL",
            activo=True,
        )
        rol = Rol(
            nombre=ROL_DESARROLLO,
            descripcion=DESCRIPCION_ROL,
            activo=True,
        )
        db.add_all([corredora, rol])
        db.flush()  # Obtiene UUID de corredora e ID serial del rol.

        usuario = Usuario(
            corredora_id=corredora.id,
            rol_id=rol.id,
            nombre_completo=nombre,
            correo=correo,
            hash_password=hash_password(password),
            mfa_habilitado=False,
            activo=True,
        )
        db.add(usuario)
        db.flush()
        db.commit()

        print("\nINICIALIZACIÓN EXITOSA")
        print(f"Corredora ID: {corredora.id}")
        print(f"Rol: {rol.nombre} (ID {rol.id})")
        print(f"Usuario ID: {usuario.id}")
        print(f"Correo: {usuario.correo}")
        print("La contraseña no se muestra ni se almacena en texto plano.")
        print("MFA queda deshabilitado inicialmente; podrá activarse después desde la API.")
        return 0

    except IntegrityError as exc:
        db.rollback()
        print("\nNo se pudieron insertar los datos por una restricción de PostgreSQL.")
        print(f"Detalle: {exc.orig}")
        return 3
    except (SQLAlchemyError, RuntimeError, ValueError) as exc:
        db.rollback()
        print(f"\nError durante la inicialización: {exc}")
        return 4
    finally:
        db.close()
        password = ""  # Reduce la vida de la referencia local a la contraseña.


if __name__ == "__main__":
    sys.exit(main())
