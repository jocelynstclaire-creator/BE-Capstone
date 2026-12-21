### Quantum-AI Experiment Records Manager (quantum_core)

A Flask REST API for logging, tracking, and managing quantum‑AI experiment runs with JWT authentication, role-based access control (RBAC), and per-user resource ownership.

### Resource Domain & User Story

Domain: Quantum‑AI experiment records



“As a quantum‑AI researcher, I want to track and update the parameters, status, and recorded results of my experiment runs so that I can see which ideas are queued, running, completed, or failed — while keeping my records private.”


### Project Pitch

This backend service manages quantum‑AI experiment records for individual researchers. Each experiment record belongs to a single logged‑in user, who can create, view, update, and delete records they own.


Authentication uses HS256 Bearer JWTs, with public endpoints for registration and login and authenticated endpoints for all profile, admin, and experiment operations.


Item endpoints enforce ownership and role rules using a privacy-preserving 404 strategy so experiment IDs belonging to other users are never discoverable.

### Tech Stack

Backend: Python 3.11+, Flask (application factory + modular Blueprints)
Database & migrations: SQLite (instance/dev.db), Flask-SQLAlchemy, Flask-Migrate (Alembic)
Authentication: PyJWT (HS256 Bearer tokens) & werkzeug.security (scrypt password hashing)

### Prerequisites

Python 3.11+
Git

### Local Installation & Running the App

Clone the repository and enter the project folder:

```git clone https://github.com/jocelynstclaire-creator/BE-Capstone.git```
```cd BE_Capstone```

Create and activate a virtual environment:

```python3 -m venv .venv```
```source .venv/bin/activate```

Install dependencies:

```pip install -r requirements.txt```

Configure environment variables:

Copy .env.example to .env and fill in your local values:

```cp .env.example .env```

Apply database migrations:

```flask db upgrade```

Run the development server (port 5001):

```flask run --port 5001```

### Environment Variables (.env)

Variable	Description	Example / Default
FLASK_APP	Flask application factory entrypoint	quantum_core:create_app
FLASK_DEBUG	Enable debug mode and auto-reloader (1 or 0)	1
APP_ENV	Application config profile	development
DATABASE_URL	SQLAlchemy database URI	sqlite:///dev.db
JWT_SECRET_KEY	Secret key used to sign HS256 JWTs	<your-random-secret>
JWT_ACCESS_TOKEN_EXPIRES	Access token lifetime in seconds	3600

### CLI Commands

Create an administrator account safely outside HTTP:

```Bash
flask create-admin --username admin --password <your_password_here>```

### Roles & Authorization Rules

researcher (default):
Can create experiments and read, update, or delete only their own experiments.

lab_lead:

Full read/write/delete access to their own experiments.
Read-only oversight across any user’s experiment via GET /experiments/<id>.
Cannot PATCH or DELETE another user’s experiment.

admin:

Full read/write/delete access across all experiments.
Access to GET /admin/panel.
Privacy-preserving 404:
Unauthorized requests to /experiments/<id> return 404 NOT_FOUND (not 403_FORBIDDEN) so experiment IDs owned by other users are never leaked.

### Authorization matrix for /experiments

Legend:

✅ allowed

❌ denied (returns 404 NOT_FOUND after successful authentication)


Role	Ownership	GET /experiments/<id>	PATCH /experiments/<id>	DELETE /experiments/<id>
researcher	Own experiment	✅ (owner)	✅ (owner)	✅ (owner)
researcher	Others'	❌ (404)	❌ (404)	❌ (404)
lab_lead	Own experiment	✅ (owner)	✅ (owner)	✅ (owner)
lab_lead	Others'	✅ (read-only bypass)	❌ (404)	❌ (404)
admin	Any experiment	✅ (bypass)	✅ (bypass)	✅ (bypass)

Notes:


All rows above assume successful authentication via @require_auth (valid JWT).
Any authentication failure (missing/invalid/expired token) returns 401 and never reaches the ownership helper.
Any authorization failure after a valid token returns the same privacy-preserving 404 from _get_authorized_experiment.
How Authorization Is Implemented

### Authentication


All experiment, profile, and admin endpoints use a shared @require_auth decorator.
@require_auth:
Extracts and verifies a Bearer JWT (HS256).
On success, populates:
g.current_user_id
g.current_user_role
g.current_token_iat
On failure, returns:
401 TOKEN_EXPIRED for expired tokens
401 INVALID_TOKEN for invalid or missing tokens

### Ownership & Roles


All GET, PATCH, and DELETE requests to /experiments/<int:experiment_id> go through a shared helper:

```_get_authorized_experiment(experiment_id: int, write: bool = False)```

This helper:


Loads the experiment by primary key:

If no row exists → returns a standard 404 NOT_FOUND response.

Evaluates ownership and role-based access:

Owner (experiment.user_id == g.current_user_id), any role:
Always allowed for read/write/delete on their own experiments.
Admin (g.current_user_role == "admin"):
Full bypass for any experiment on GET, PATCH, and DELETE.
Lab lead (g.current_user_role == "lab_lead"):
Read-only bypass on GET (can view any user’s experiment for oversight when write=False).
No write bypass: PATCH and DELETE still require ownership or admin (write=True denies non-owners).
Returns either:

(experiment, None) if the caller is authorized, or
(None, error_response) if the experiment is missing or the caller is not allowed.

Each route handler uses this pattern:


Call _get_authorized_experiment(experiment_id, write=<True/False>).
If error_response is not None, return it immediately.
Otherwise, proceed with serialization, update, or delete.

This guarantees that no update or delete occurs before authorization passes and that non-owners receive the same 404 NOT_FOUND as for a truly missing experiment, preserving privacy.

### API Endpoints

Health

GET /health — Service health check (200 OK).
Authentication (/auth)

GET /auth/ping — Auth blueprint check (200 OK).
POST /auth/register — Register a new user (username, password) with default role researcher (201 Created).
POST /auth/login — Authenticate and receive a Bearer JWT (200 OK).

Users & Admin

GET /profile — Return the authenticated user’s profile (@require_auth).
PATCH /profile — Update the authenticated user’s username (@require_auth; ignores non-allowlisted fields such as role or password).
GET /profile/security — Development-only token diagnostic returning id, role, and iat (@require_auth).
GET /admin/panel — Admin-only endpoint (@require_auth + role == "admin", returns 403 FORBIDDEN otherwise).
Experiments (/experiments)

GET /experiments/ping — Authenticated experiments blueprint check (@require_auth).

POST /experiments — Create a new experiment owned by the authenticated user (@require_auth, 201 Created).

GET /experiments — List all experiments owned by the authenticated user, newest first (@require_auth, 200 OK).

GET /experiments/<int:experiment_id> — Fetch a single experiment if caller is:

the owner,
a lab_lead (read-only oversight), or
an admin.
Returns 200 OK on success or 404 NOT_FOUND (privacy-preserving) on failure.
PATCH /experiments/<int:experiment_id> — Partially update allowlisted fields (name, description, backend, shots, circuit_depth, status, results_json) when caller is the owner or an admin (@require_auth, returns 200, 400, or 404 NOT_FOUND).

DELETE /experiments/<int:experiment_id> — Delete an experiment when caller is the owner or an admin (@require_auth, returns 204 No Content or 404 NOT_FOUND).

### API Error Matrix

All errors share the same JSON shape:

```json
{
  "code": "<ERROR_CODE>",
  "message": "<Human-readable description>"
}

HTTP Status	Code	Typical Scenario	Example Endpoint(s)
400	MISSING_FIELD	Required JSON field is missing from the request body	POST /auth/register, POST /experiments
400	INVALID_FIELD	Field is present but fails validation (bad type, value out of range, etc.)	POST /experiments
400	USERNAME_REQUIRED	Username is missing from the registration payload	POST /auth/register
400	USERNAME_TOO_SHORT	Username fails minimum length validation	POST /auth/register
400	USERNAME_TOO_LONG	Username exceeds maximum allowed length	POST /auth/register
400	BAD_REQUEST	Framework-level bad request (e.g. malformed JSON) not handled elsewhere	Any
401	INVALID_CREDENTIALS	Login attempt with wrong username and/or password	POST /auth/login
401	TOKEN_EXPIRED	JWT access token is valid but past its expiration time	Any protected endpoint
401	INVALID_TOKEN	Missing, malformed, or otherwise invalid JWT Bearer token	Any protected endpoint
401	UNAUTHORIZED	Framework-level 401 (no valid authentication) not caught by decorators	Any
403	FORBIDDEN	Authenticated user lacks the required role/permission	GET /admin/panel (non‑admin caller)
404	NOT_FOUND	Resource does not exist or is hidden for privacy	GET /experiments/<id>, missing users, unknown routes
405	METHOD_NOT_ALLOWED	HTTP method is not allowed on a valid route	PUT /auth/login, wrong method on any path
500	INTERNAL_SERVER_ERROR	Unhandled server error / bug, caught by the global 500 handler	Any (e.g. /boom in development)


Tech Stack

• Backend: Python 3.11+, Flask (create_app factory + modular Blueprints), Gunicorn
• Databases & Migrations: PostgreSQL 16 (via Docker Compose) & SQLite (instance/dev.db for local dev), Flask-SQLAlchemy, Flask-Migrate (Alembic)
• Authentication & Security: PyJWT (HS256 Bearer tokens) & werkzeug.security (scrypt password hashing)
• Containerization: Docker & Docker Compose

Prerequisites

• Python 3.11+ and Git (for local virtual environment setup)
• Docker & Docker Compose (docker compose CLI v2+) installed and running (for standalone container and Compose setup)

Local Setup (Python Virtual Environment)

1. Clone the repository and enter the project folder:
```bash
git clone https://github.com/jocelynstclaire-creator/BE-Capstone.git
cd BE_Capstone```

2. Create and activate a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate```

3. Install dependencies:
```bash
pip install -r requirements.txt```

4. Configure environment variables:
Copy .env.example to .env and set your local values:
```bash
cp .env.example .env```

5. Apply database migrations:
```bash
flask db upgrade```

6. Run the development server (port 5001):
```bash
flask run --port 5001```


Environment Variables (.env)


Variable Description Example / Default

FLASK_APP
 Flask application factory entrypoint quantum_core:create_app
FLASK_DEBUG
 Enable debug mode and auto-reloader (1 or 0) 1
APP_ENV
 Application config profile (development, testing, production) development
DATABASE_URL
 SQLAlchemy database URI sqlite:///dev.db
JWT_SECRET_KEY
 Secret key used to sign HS256 JWTs <your-random-secret>
JWT_ACCESS_TOKEN_EXPIRES
 Access token lifetime in seconds 3600


CLI Commands

Create an administrator account safely outside HTTP:
```bash
flask create-admin --username admin --password any_pswd```

Running with Standalone Docker

Use this flow to build and run the single API container (quantum-core-api) with SQLite on port 8000:
1. Create a local docker.env file at the project root (ignored by Git and .dockerignore):env
```APP_ENV=development
DATABASE_URL=sqlite:////app/instance/dev.db
JWT_SECRET_KEY=<your-random-secret>
JWT_ACCESS_TOKEN_EXPIRES=3600```

2. Build the Docker image:
```bash
docker build -t quantum-core-api .```

3. Run the container on port 8000:
```bash
docker run --rm --name quantum-core-container --env-file docker.env -p 8000:8000 quantum-core-api```

4. Verify health check (200 OK):
```bash
curl -i http://localhost:8000/health```

5. Stop the container:
```bash
docker stop quantum-core-container```



Docker Compose (PostgreSQL)

Run the full multi-container stack (web Flask/Gunicorn API + db PostgreSQL 16 with persistent volume postgres_data) using Docker Compose.

1. Prerequisites

• Docker and Docker Compose (docker compose CLI v2+) installed and running.

2. Environment Setup

1. Create a local docker.env file at the project root (modeled on .env.example; never commit docker.env to Git) with these variable names:
 • APP_ENV (e.g., development)
 • DATABASE_URL (used for standalone container runs; Compose automatically overrides this for web to point at @db:5432)
 • JWT_SECRET_KEY (your random secret signing key)
 • JWT_ACCESS_TOKEN_EXPIRES (e.g., 3600)
2. Optional: If you want custom PostgreSQL credentials instead of the built-in postgres / postgres / quantum_core defaults, set POSTGRES_USER, POSTGRES_PASSWORD, and POSTGRES_DB in a root .env file.

3. Start the Stack & Run Database Migrations

1. Build and start both containers in the background:
```bash
docker compose up --build -d```

2. Apply Alembic database migrations inside the web container against PostgreSQL:
```bash
docker compose exec web flask db upgrade```


4. End-to-End API Verification (http://localhost:8000)

Run these commands in order to verify registration, login, experiment creation, and paginated listing against PostgreSQL:
1. Register a new user (POST /auth/register -> 201 Created):
```bash
curl -i -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "compose_user", "password": "password123"}'```

2. Log in to obtain a JWT (POST /auth/login -> 200 OK):
```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "compose_user", "password": "password123"}' \
  | python -c 'import sys, json; print(json.load(sys.stdin)["access_token"])')```

3. Create an experiment (POST /experiments -> 201 Created):
```bash
curl -i -X POST http://localhost:8000/experiments \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Compose Postgres Run", "backend": "ibmq_qasm_simulator", "shots": 2048}'```

4. List paginated experiments (GET /experiments?page=1&per_page=10 -> 200 OK):
```bash
curl -i -H "Authorization: Bearer $TOKEN" "http://localhost:8000/experiments?page=1&per_page=10"```


5. Volume Persistence Check (postgres_data)

Verify that database records survive stopping and recreating the containers (without -v):
1. Stop and remove the containers while preserving the postgres_data volume:
```bash
docker compose down```

2. Start the stack again:
```bash
docker compose up -d```

3. Log in again and confirm your experiment is still returned (200 OK):
```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "compose_user", "password": "password123"}' \
  | python -c 'import sys, json; print(json.load(sys.stdin)["access_token"])')

curl -i -H "Authorization: Bearer $TOKEN" "http://localhost:8000/experiments?page=1&per_page=10"```

Note: docker.env is used only by the web service; the db service reads POSTGRES_* from .env / host env or falls back to defaults (postgres / postgres / quantum_core).


Live Deployment (Render + Neon PostgreSQL)

• Live Base URL: https://be-capstone-947g.onrender.com
• Host & Runtime: Render Web Service built from ./Dockerfile (branch unit-4-docker, health check path /health)
• Database: Neon PostgreSQL (postgresql+psycopg://...?sslmode=require), migrated via flask db upgrade
• Parity Verification: Confirmed identical HTTP status codes (201 Created on POST /auth/register, 200 OK on POST /auth/login, 201 Created on POST /experiments) and JSON response shapes between local Docker Compose and the live Render deployment.


### Future Extensions

This project intentionally focuses on a clean, well-structured REST backend for quantum‑AI experiment records. Natural next extensions include:


ID-based user administration (/users/{user_id}):
Add admin-only endpoints to inspect or manage users and roles, with explicit 403 FORBIDDEN responses for non-admin callers.

Experiment filtering, tagging, and search:
Support query parameters such as /experiments?status=completed&tag=qaoa for status-based filtering, tagging, and simple search over a user’s experiments.

Result metrics and analytics:
Store structured result metrics (e.g., fidelity, energy, success probability) and expose summary endpoints like /analytics/experiments for aggregate views.

Versioning of experiment runs:
Allow multiple runs per experiment record modeled as a nested resource (e.g., /experiments/{experiment_id}/runs) to track parameter sweeps and repeated trials.

Collaboration and sharing:
Introduce optional team-sharing controls (e.g., shared projects or teams) while keeping private experiments isolated by default and preserving existing ownership rules.