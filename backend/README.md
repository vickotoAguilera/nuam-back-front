# Backend — Mantenedor de Calificaciones Tributarias nuam

Backend API desarrollado con Python, FastAPI, SQLAlchemy 2 y PostgreSQL.

## Requisitos

- Python 3.13 recomendado.
- PostgreSQL 15 o superior.
- Dependencias indicadas en `requirements.txt`.
- Acceso a una base de datos donde el DDL del proyecto ya esté desplegado.

## Instalación

Desde esta carpeta (`backend/`):

```bash
python -m pip install -r requirements.txt
```

Copia `.env.example` a `.env` y configura `DATABASE_URL` con las credenciales de tu entorno. No subas `.env` al repositorio.

Ejemplo de URL:

```text
postgresql+psycopg://usuario:clave@localhost:5432/nuam
```

## Ejecución

```bash
uvicorn app.main:app --reload
```

Documentación interactiva: `http://127.0.0.1:8000/docs`.

## Pruebas

```bash
python -m pytest -q
```

Las pruebas incluidas validan el registro de modelos ORM y la inicialización de los repositorios. No requieren una conexión real a PostgreSQL.

## Persistencia y base de datos

- Los modelos ORM representan las nueve tablas descritas en el DDL del proyecto.
- Este backend no crea, altera ni elimina tablas automáticamente.
- El DDL continúa siendo responsabilidad del integrante encargado de la base de datos.
- Los repositorios no ejecutan `commit()` ni `rollback()`: la transacción debe coordinarse desde la capa de servicios.
- La conexión real a PostgreSQL debe probarse en el entorno de desarrollo con las credenciales correspondientes.

## Estado funcional

La estructura de API, modelos, configuración y repositorios está incluida. Varias rutas HTTP existentes siguen siendo respuestas provisionales (`placeholder`) y todavía requieren su implementación y conexión con servicios, autenticación y autorización antes de considerar el sistema apto para producción.

## Estructura principal

```text
backend/
├── app/
│   ├── api/
│   │   └── routes/
│   ├── core/
│   ├── models/
│   ├── repositories/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```
