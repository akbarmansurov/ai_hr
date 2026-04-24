# AIHR — AI-Powered HR Testing Platform

![Python](https://img.shields.io/badge/python-3.13-blue)
![Mypy](https://img.shields.io/badge/mypy-strict-success)

A platform for testing job candidates with automated AI-powered answer evaluation via Google Gemini. HR managers create exams with configurable rules, invite candidates by email, and the system scores answers, generates summaries, and produces reports with accept/reject decisions.

## Tech Stack

**Backend:** FastAPI, Python 3.13, SQLAlchemy 2.0+ (async), Pydantic v2
**Database:** PostgreSQL 18, Alembic (migrations)
**Task Queue:** Celery, RabbitMQ (broker), Redis (result backend)
**AI:** Google Gemini API
**Infrastructure:** Docker Compose, Nginx, Gunicorn + Uvicorn
**Code Quality:** Mypy, Ruff, pre-commit, Pytest

## Architecture

```
src/
├── core/              # Shared infrastructure
│   ├── ai/            # AI clients (Gemini) and service layer
│   ├── database/      # BaseRepository, Unit of Work, sessions
│   ├── email_service/ # Email delivery via FastAPI-Mail
│   ├── errors/        # Custom exceptions and handlers
│   ├── limiter/       # Rate limiting
│   ├── redis/         # Caching layer
│   └── patterns/      # Singleton and other patterns
├── user/              # Users, authentication, roles
│   └── auth/          # JWT, permissions, role matrix
├── questions/         # Question bank and categories
├── exams/             # Exams and question selection rules
├── attempts/          # Attempts, answers, AI evaluation, reports
│   └── tasks/         # Celery: evaluate, expire, notify
└── system/            # Health check
```

**Patterns:** Repository → Service (CRUD) → UseCase (business logic) → Router. Transactions managed via Unit of Work.

## Quick Start

### 1. Clone and Configure

```bash
git clone <repo-url>
cd AIHR_test
cp .env.example .env
```

Edit `.env` and fill in the required values:

- `POSTGRES_PASSWORD` — PostgreSQL password
- `GEMINI_API_KEY` — Google Gemini API key
- `JWT_USER_SECRET_KEY`, `JWT_ADMIN_SECRET_KEY`, and other JWT secrets
- `EMAIL_USER`, `EMAIL_PASSWORD` — SMTP credentials for sending invitations
- `SUPER_ADMIN_EMAIL`, `SUPER_ADMIN_PASSWORD` — superadmin credentials

### 2. Start

```bash
make deploy-prod
```

This builds and starts all containers: app, postgres, redis, rabbitmq, celery, nginx.

### 3. Apply Migrations

```bash
make migrate
```

### 4. Create Superadmin

```bash
docker compose -f infra/docker-compose.yml exec app python -m scripts.create_superadmin
```

### 5. Seed the Question Bank

```bash
docker compose -f infra/docker-compose.yml exec app python -m scripts.seed_questions
```

The API will be available at `http://localhost:8001`. Swagger UI at `http://localhost:8001/docs`.

## Core Workflow

1. **Admin** creates an HR user (`POST /v1/users/hr`)
2. **HR** creates categories and questions (`POST /v1/questions/categories`, `POST /v1/questions`)
3. **HR** creates an exam with question selection rules (`POST /v1/exams`)
4. **HR** invites a candidate by email (`POST /v1/attempts/invite`) — the candidate receives a link with a unique token
5. **Candidate** starts the test (`POST /v1/attempts/{token}/start`) — a timer begins (20 or 30 min)
6. **Candidate** submits answers (`POST /v1/attempts/{id}/answers`)
7. **Candidate** finishes the test (`POST /v1/attempts/{id}/submit`)
8. **Celery** triggers AI evaluation: each answer is scored 0–100, a summary is generated
9. **HR** views the report (`GET /v1/attempts/{id}/report`) with scores, decision, and rationale

## API Endpoints

| Group | Path | Description |
|-------|------|-------------|
| Users | `POST /v1/users/auth/register` | Register a new user |
| Users | `POST /v1/users/auth/login` | Log in (JWT) |
| Users | `GET /v1/users/me` | Current user profile |
| Users | `POST /v1/users/hr` | Create HR user (admin only) |
| Questions | `POST /v1/questions/categories` | Create a category |
| Questions | `POST /v1/questions` | Create a question |
| Questions | `GET /v1/questions` | List questions |
| Exams | `POST /v1/exams` | Create an exam |
| Exams | `GET /v1/exams` | List exams |
| Exams | `GET /v1/exams/{id}/questions` | Preview assembled questions |
| Attempts | `POST /v1/attempts/invite` | Invite a candidate |
| Attempts | `POST /v1/attempts/{token}/start` | Start the test |
| Attempts | `POST /v1/attempts/{id}/answers` | Submit an answer |
| Attempts | `POST /v1/attempts/{id}/submit` | Finish the test |
| Attempts | `GET /v1/attempts/{id}/report` | View AI evaluation report |
| System | `GET /health` | Health check |

## Roles and Permissions

- **ADMIN** — full access: user management, questions, exams, reports
- **HR** — manage questions, exams, invite candidates, view reports
- **CANDIDATE** — start test, submit answers, finish test

## AI Evaluation

Each answer is scored by Gemini on a 0–100 scale, calibrated by question difficulty (1–5). The final score is calculated as:

```
total = technical_score × technical_weight + soft_score × soft_weight
```

If one category has no questions, the full weight is redistributed to the other. The decision (accept/reject) is determined by the exam's `pass_threshold`.

Prompt injection protection is implemented at two levels: system prompt instructions that mark candidate input as untrusted, and regex-based detection that catches common injection patterns before they reach the AI.

## Celery Tasks

| Task | Trigger | Description |
|------|---------|-------------|
| `evaluate_attempt` | On submit | AI scoring of all answers |
| `expire_overdue_attempts` | Every 2 min | Expire attempts past their deadline |
| `send_invite_email` | On invite | Send invitation email to candidate |
| `cleanup_unverified_users` | Periodic | Remove unverified user accounts |

## Ports

- Nginx: 8000 → app:8001
- App direct: 8001
- Postgres: 5432
- Redis: 6379
- RabbitMQ: 5672 (AMQP), 15672 (UI)

## Dependencies (pip-tools)

- Source files: `infra/requirements/*.in` contain direct dependencies.
- Lockfiles: `infra/requirements/*.txt` are generated by `pip-compile`.
- Update lockfiles: `make req-compile`
- Sync environment: `make req-sync-dev` / `make req-sync-prod`

## Security

- CI runs `bandit` for static analysis, `pip-audit` for dependency vulnerabilities, and `gitleaks` for secret detection.
- Rate limiting via Redis-backed `RateLimiter` with in-memory fallback.
- Pre-commit hooks enforce code quality on every commit.

## Environment Variables

See `.env.example` for the full list. Key groups: application settings, PostgreSQL, Redis, RabbitMQ, JWT secrets, SMTP, AI (Gemini API).
