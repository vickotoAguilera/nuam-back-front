# Repositorios de persistencia

Los repositorios encapsulan consultas y cambios sobre los modelos SQLAlchemy.
No ejecutan `commit()` ni `rollback()`: la transacción pertenece al servicio que
coordina el caso de uso. `flush()` se utiliza para sincronizar cambios dentro de
la transacción actual y obtener valores generados por PostgreSQL.

## Repositorios implementados

- `CorredoraRepositorio`: consulta por identificador, código y RUT; listado y
  cambio de estado.
- `RolRepositorio`: consulta por identificador y nombre; listado y cambio de
  estado.
- `UsuarioRepositorio`: consultas por correo e identificador con aislamiento
  por corredora; creación, perfil, rol, estado, contraseña y último acceso.
- `InstrumentoRepositorio`: consulta por identificador y nemotécnico; búsqueda
  paginada, creación y cambio de estado.

## Reglas de uso

1. Instanciar el repositorio con la sesión recibida por el servicio.
2. Aplicar autorización y validar la pertenencia a la corredora en el servicio.
3. Ejecutar la operación del repositorio.
4. Confirmar la transacción desde el servicio cuando el caso de uso haya
   terminado correctamente; ante un error, ejecutar `rollback()`.
5. No exponer `hash_password` ni `mfa_secreto` en respuestas HTTP.

Las operaciones de baja se implementan como cambio del campo `activo`, no como
borrado físico. No se implementan operaciones de borrado para estas entidades.
