# Construction Project ERP — Django Backend

Web API for the Construction Project ERP & Inventory Management System (SRS v2.0).

## Stack

- Python 3.11+
- Django 5.x
- Django REST Framework + SimpleJWT
- PostgreSQL (SQLite fallback for local dev without Postgres)

## Quick Start

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env

# SQLite (default if DATABASE_URL unset) — fastest local start
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

### PostgreSQL

```bash
# Set in .env
DATABASE_URL=postgres://postgres:postgres@localhost:5432/construction_erp

python manage.py migrate
python manage.py seed_data
```

## Default Admin (after seed)

| Field | Value |
|---|---|
| Email | `admin@construction-erp.local` |
| Password | `Admin123!` |

## API Endpoints

| URL | Description |
|---|---|
| http://127.0.0.1:8000/api/docs/ | Swagger UI |
| http://127.0.0.1:8000/api/v1/auth/login/ | JWT login |
| http://127.0.0.1:8000/api/v1/auth/me/ | Current user |
| http://127.0.0.1:8000/api/v1/projects/ | Projects |
| http://127.0.0.1:8000/admin/ | Django admin |

### Login

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@construction-erp.local", "password": "Admin123!"}'
```

Use `email` and `password` in the JSON body (not `username`).

### Project-scoped routes

Include header on nested routes:

```http
Authorization: Bearer <access_token>
X-Project-Id: <project-uuid>
```

Example:

```http
GET /api/v1/projects/{project_id}/wbs/nodes/tree/
```

## Project Structure

```
backend/
├── config/           # Django settings, root URLs
├── common/           # Shared choices, permissions, middleware
├── apps/
│   ├── accounts/     # Users, roles, JWT auth
│   ├── projects/     # Projects, member assignment
│   ├── masterdata/   # Materials, units, vendors
│   ├── wbs/          # Work breakdown structure
│   ├── estimations/  # BOQ / quantity engine
│   ├── requisitions/
│   ├── inventory/
│   ├── procurement/
│   ├── finance/
│   ├── execution/
│   ├── workflows/
│   ├── attachments/
│   ├── notifications/
│   ├── audit/
│   └── sync/
└── manage.py
```

## Sprint 1 Status (implemented)

- [x] JWT auth (login, refresh, logout, me)
- [x] User management (admin)
- [x] Roles & permissions
- [x] Projects CRUD + member assignment
- [x] Master data API
- [x] WBS with tree + submit/revise
- [x] Estimations + quantity calculator
- [x] Workflow engine (seed + approve/reject)
- [x] Project middleware + RBAC
- [x] Standard error format
- [x] OpenAPI docs

## Related Docs

- SRS & delivery plan: `../docs/`
- PostgreSQL schema: `../database/schema/`
- API spec: `../api/docs/API_SPEC_DJANGO.md`
