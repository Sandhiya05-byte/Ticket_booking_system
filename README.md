# Event Ticket Booking System

A full-stack event ticket booking application built for the Incubyte Software Craftsperson Apprenticeship assessment.

## Features

- User registration and login
- JWT authentication and bcrypt password hashing
- Administrator and user roles
- Event creation, update, deletion, search, filtering, and seat addition
- Atomic ticket booking and availability control
- Booking history and exact-once cancellation
- Administrator dashboard metrics
- Responsive React and Tailwind interface
- REST API tested with Pytest and HTTPX

## Technology

| Area | Technology | Reason |
|---|---|---|
| API | Python, FastAPI | Fast, typed REST APIs with OpenAPI support |
| ORM | SQLAlchemy | Separation of database models and relationships |
| Database | SQLite | Simple local development and assessment portability |
| Validation | Pydantic | Request validation and clear HTTP 422 responses |
| Authentication | python-jose, bcrypt, passlib | Signed JWTs and one-way password hashing |
| Testing | Pytest, HTTPX | Unit, integration, constraint, and concurrency tests |
| Frontend | React, Vite, JavaScript | Component-based responsive interface |
| Styling | Tailwind CSS | Utility-first responsive layouts |
| Routing | React Router | Public and protected frontend routes |
| HTTP | Axios | Centralized API requests and JWT attachment |

## Architecture

```text
frontend/
  src/
    api.js
    AuthContext.jsx
    components/
    pages/

backend/
  app/
    api/
    core/
    models/
    schemas/
    services/
    database.py
    main.py
  tests/
```

FastAPI routes are kept separate from Pydantic schemas, SQLAlchemy models, and booking/event services. The frontend uses React Context for authentication state and Axios interceptors for the bearer token.

## Database schema

### Users

- `id`: primary key
- `name`
- `email`: unique
- `hashed_password`
- `role`: `user` or `admin`
- `created_at`

### Events

- `id`: primary key
- `code`: unique
- `name`, `venue`, `category`
- `start_time`, `end_time`
- `ticket_price`
- `total_seats`, `available_seats`
- `created_at`, `updated_at`

### Bookings

- `id`: primary key
- `user_id`: foreign key to `users`
- `event_id`: foreign key to `events`
- `quantity`
- `ticket_price`: booking-time snapshot
- `total_price`
- `status`: `confirmed` or `cancelled`
- `booked_at`, `cancelled_at`

Database constraints enforce positive quantities, non-negative prices/seats, available-seat ranges, and foreign-key integrity.

## API overview

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/auth/register` | Public |
| POST | `/api/auth/login` | Public |
| GET | `/api/users/me` | Authenticated |
| GET | `/api/events` | Public |
| POST | `/api/events` | Admin |
| PATCH | `/api/events/{event_id}` | Admin |
| DELETE | `/api/events/{event_id}` | Admin |
| POST | `/api/events/{event_id}/seats` | Admin |
| POST | `/api/bookings` | Authenticated |
| GET | `/api/bookings/me` | Authenticated |
| POST | `/api/bookings/{booking_id}/cancel` | Owner |
| GET | `/api/admin/dashboard` | Admin |
| GET | `/health` | Public |

Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs`.

## Local setup

### Backend

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload
```

Copy `backend/.env.example` to `backend/.env` and replace secrets before deployment.

Create demo accounts and upcoming events:

```powershell
& .\.venv\Scripts\python.exe backend/seed.py
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Set `VITE_API_URL` in `frontend/.env` when the API is not at `http://127.0.0.1:8000`.

## Test and quality commands

```powershell
python -m pytest backend/tests -q
python -m pytest backend/tests -q --junitxml=backend/test-results.xml --cov=backend/app --cov-report=term-missing --cov-report=xml:backend/coverage.xml
cd frontend
npm run lint
npm run build
```

Latest verified backend result: **34 passed**, with **89% statement coverage**.

## Screenshots

Place final UI screenshots in `screenshots/`:

- `screenshots/login.png`
- `screenshots/events.png`
- `screenshots/bookings.png`
- `screenshots/admin-dashboard.png`

## My AI Usage

AI assistance was used as a senior engineering mentor for project structure, test-driven development, implementation review, explanations, and commit preparation. AI-generated code was executed and verified locally rather than accepted without testing. The final repository and technical decisions remain for the developer to review and run.

The AI assistance is also documented in this repository's commit trailers and original prompts will be preserved in `prompts/` when exported.

## Limitations and future improvements

- SQLite is sufficient for assessment and local use but not high-concurrency production deployments.
- The JWT is stored in localStorage for assessment simplicity. Production could use Secure HttpOnly cookies and refresh-token rotation.
- Event deletion does not yet implement soft deletion for historical bookings.
- Frontend automated browser workflow tests are not yet implemented.
- Database migrations should use Alembic before production schema changes.
- PostgreSQL, Redis caching, structured logging, metrics, and CI/CD are future infrastructure improvements.
