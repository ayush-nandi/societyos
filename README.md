# SocietyOS

SocietyOS uses React, TypeScript, Vite, and Tailwind CSS for the frontend, with
FastAPI, SQLAlchemy, PostgreSQL, and Alembic for the backend.

## Requirements

- Node.js 20.19+ or 22.12+
- Python 3.10+
- PostgreSQL

## Setup

1. Install frontend packages:

   ```bash
   npm install
   ```

2. Create and activate a Python virtual environment, then install backend
   dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

   On Windows, activate with `.venv\Scripts\activate`.

3. Copy `.env.example` to `.env` and set `DATABASE_URL` to your PostgreSQL
   connection string.

4. Start the API and frontend in separate terminals:

   ```bash
   python -m uvicorn app.main:app --reload --app-dir backend
   npm run dev
   ```

The API health endpoint is available at `http://localhost:8000/api/health`;
interactive API documentation is at `http://localhost:8000/docs`. Vite proxies
`/api` requests to the backend.

## Database migrations

With the virtual environment active and the database available:

```bash
alembic upgrade head
```

Create a migration after adding SQLAlchemy models with:

```bash
alembic revision --autogenerate -m "describe the schema change"
```

## Useful commands

```bash
npm run dev       # frontend development server
npm run build     # type-check and build frontend
npm run preview   # preview the production frontend build
```
