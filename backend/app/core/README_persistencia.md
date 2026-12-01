# Persistencia PostgreSQL

La capa de persistencia utiliza SQLAlchemy 2 y psycopg 3. Los nueve modelos ORM representan las tablas existentes en los esquemas `core`, `tributario` y `auditoria` del DDL entregado para el proyecto.

## Configuración

Definir `DATABASE_URL` como variable de entorno. Se admiten estas formas:

- `postgresql://usuario:clave@localhost:5432/nuam`
- `postgresql+psycopg://usuario:clave@localhost:5432/nuam`

Ambas se normalizan internamente para utilizar psycopg 3. Opcionalmente, definir `DATABASE_ECHO=true` para registrar sentencias SQL durante desarrollo.

No es obligatorio crear un archivo `.env`; la configuración se obtiene desde el entorno de ejecución.

## Sesiones y transacciones

Los endpoints que requieran persistencia deben declarar una dependencia `db: Session = Depends(get_db)`. La dependencia abre y cierra una sesión por solicitud. Los servicios son responsables de ejecutar `commit()` y `rollback()` explícitamente según el caso de uso. La dependencia no confirma transacciones automáticamente.

## Correspondencia con el DDL

- Se conservan los tres esquemas y las nueve tablas.
- Se representan las claves primarias, foráneas, restricciones `CHECK`, restricciones `UNIQUE`, valores predeterminados e índices declarados en el DDL.
- `factores_mensuales` contiene explícitamente los factores `factor_08` a `factor_37`, con `NUMERIC(10, 8)`.
- `auditoria.trazabilidad.registro_id` permanece como UUID, tal como está definido en el DDL.
- La inmutabilidad de `auditoria.trazabilidad` continúa siendo responsabilidad del trigger PostgreSQL `trg_inmutabilidad_auditoria` y su función asociada.

## Límites operacionales

- No se ejecuta `Base.metadata.create_all()`.
- No se generan migraciones ni se altera el esquema de la base de datos.
- El motor se crea de forma diferida: importar la aplicación no requiere que `DATABASE_URL` esté configurada.
- No se debe asumir que los modelos ORM sustituyen el DDL: el script SQL sigue siendo la fuente de verdad del esquema físico.
