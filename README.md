## Resource Domain

**Quantum‑AI Experiment Records**

## User Story

> “As a quantum‑AI researcher, I want to update the status and results of my experiment records so that I can see which ideas worked, failed, or need follow‑up.”

## Function

This backend API lets researchers register accounts, log in securely, and manage their own quantum-AI experiment records. It tracks experiment parameters, outcomes ('worked', 'failed', 'needs follow-up'), and recorded results with owner-only privacy controls.

## Project Pitch

This backend service manages quantum‑AI experiment records for individual researchers. Each experiment record belongs to a single logged‑in user, who can only access and modify records they own. Authenticated users can create new experiment records and list their own records to track progress. They can also update a record’s status—such as *worked*, *failed*, or *needs follow‑up*—along with its recorded results. All operations happen through backend endpoints focused on data ownership and state updates.

## API Overview

This backend exposes a RESTful API for managing quantum‑AI experiment records per researcher. Authentication uses access tokens, with **public** endpoints for registration and login and **authenticated** endpoints for all profile and experiment operations. Every experiment record is **owned** by a single user; item endpoints are owner-only and use a **“privacy 404”** strategy so experiments belonging to other users are not discoverable. The API provides both **convenience profile endpoints** (`/profile`) and **ID-based user endpoints** (`/users/{user_id}`) to showcase clean resource design while keeping client integration simple.

## Setup

## Prerequisites

• Python 3.11+ installed
• Git installed

## Local Installation & Running the App

1. Clone the repository and enter the project folder:

```bash
git clone https://github.com/jocelynstclaire-creator/BE-Capstone.git
cd BE_Capstone
```

2. Create and activate a virtual environment (Mac/Linux):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Configure environment variables:

Copy .env.example to .env and fill in your local values before starting the server.

5. Run the development server:

```bash
export FLASK_APP=quantum_core:create_app
export FLASK_ENV=development
flask run
```

## Environment variables

This application reads its configuration settings from a .env file in the project root. A template file, .env.example, is included in the repository with safe placeholder values for all required variables.
Copy .env.example to .env and fill in the values before running the app:
• FLASK_APP – Entry point for the Flask application factory (e.g., quantum_core:create_app)
• FLASK_ENV – Active configuration environment (development, testing, or production)
• SECRET_KEY – Secret key used by Flask for session and cryptographic signing
• JWT_SECRET_KEY – Secret key used for signing and verifying authentication tokens
• DATABASE_URL – Database connection string for SQLAlchemy (defaults to sqlite:///dev.db in development)

## Database & migrations

This project is configured with Flask-SQLAlchemy and Flask-Migrate, and uses a local SQLite database at instance/dev.db by default in development.
No database models or migrations have been created yet, so you do not need to run any migration commands at this stage. This section will be updated with flask db upgrade instructions once the first models and migrations are added.

## REST API Endpoint Contract

### Authentication

| Method | Path             | Purpose                                                                 | Success | 400 (Bad Request)                                                                                       | 401 (Unauthorized)                                        | 403 (Forbidden)                          | 404 (Not Found)                                             | Access |
|--------|------------------|-------------------------------------------------------------------------|---------|---------------------------------------------------------------------------------------------------------|-----------------------------------------------------------|------------------------------------------|--------------------------------------------------------------|--------|
| POST   | `/auth/register` | Register a new researcher account with email/username and password.    | `201`   | Required fields missing, JSON malformed, password too weak, or email/username already taken.           | n/a                                                       | n/a                                      | n/a                                                          | Public |
| POST   | `/auth/login`    | Authenticate a researcher and return an access token + basic user info. | `200`   | Required credentials missing or JSON malformed.                                                         | Email/username or password incorrect (invalid credentials). | (Optional) Account disabled or restricted. | n/a (API does not reveal whether a user exists; uses `401`.) | Public |

### Current User Profile (Convenience Endpoints)

These always act on the *currently authenticated* user inferred from the access token.

| Method | Path        | Purpose                                                                       | Success | 400 (Bad Request)                                                                                 | 401 (Unauthorized)                               | 403 (Forbidden) | 404 (Not Found)                                        | Access        |
|--------|-------------|-------------------------------------------------------------------------------|---------|---------------------------------------------------------------------------------------------------|---------------------------------------------------|-----------------|---------------------------------------------------------|--------------|
| GET    | `/profile`  | Retrieve the currently authenticated researcher’s profile details.           | `200`   | n/a                                                                                               | Missing, invalid, or expired access token.        | n/a             | (Optional) User record no longer exists.               | Authenticated |
| PUT    | `/profile`  | Fully replace the currently authenticated researcher’s profile details.      | `200`   | Required profile fields missing, JSON malformed, or email/username already in use.               | Missing, invalid, or expired access token.        | n/a             | (Optional) User record no longer exists.               | Authenticated |
| PATCH  | `/profile`  | Partially update the current researcher’s profile (e.g., name/email/password). | `200` | Empty body, JSON malformed, invalid field values, or email/username already in use.              | Missing, invalid, or expired access token.        | n/a             | (Optional) User record no longer exists.               | Authenticated |

### User Resource (ID‑Based, “Pure REST”)

These operate on user profiles by explicit `user_id`.

In this project, non‑admin callers may only access their own `user_id`. This gives you a natural future place to introduce true admin‑only behavior (real `403` cases).

| Method | Path               | Purpose                                                           | Success | 400 (Bad Request)                                                                 | 401 (Unauthorized)                               | 403 (Forbidden)                                                                 | 404 (Not Found)                                                | Access                                  |
|--------|--------------------|-------------------------------------------------------------------|---------|-----------------------------------------------------------------------------------|---------------------------------------------------|---------------------------------------------------------------------------------|----------------------------------------------------------------|-----------------------------------------|
| GET    | `/users/{user_id}` | Retrieve profile details for the user with the given `user_id`.  | `200`   | Invalid `user_id` format.                                                         | Missing, invalid, or expired access token.        | Authenticated but not allowed (e.g., non-owner/non-admin, if you enforce that). | User not visible to caller (does not exist or not allowed).    | Authenticated (owner-only now, admin later) |
| PUT    | `/users/{user_id}` | Fully replace profile details for the user with the given `user_id`. | `200` | Required fields missing, JSON malformed, or uniqueness violation on email/username. | Missing, invalid, or expired access token.        | Authenticated but not allowed to modify this user.             | User not visible to caller.                                   | Authenticated (owner-only now, admin later) |
| PATCH  | `/users/{user_id}` | Partially update profile fields for the user with the given `user_id`. | `200` | Empty body, JSON malformed, invalid values, or uniqueness violation on email/username. | Missing, invalid, or expired access token.        | Authenticated but not allowed to modify this user.             | User not visible to caller.                                   | Authenticated (owner-only now, admin later) |

### Experiments

All experiment records are **owned** by a single researcher. Ownership is enforced on every item endpoint.

This API uses a **“privacy 404”** approach: if an experiment exists but is not owned by the caller, the API responds with `404 Not Found` so other users’ experiment IDs are not discoverable.

| Method | Path                           | Purpose                                                                                                    | Success | 400 (Bad Request)                                                                                     | 401 (Unauthorized)                               | 403 (Forbidden)                                           | 404 (Not Found)                                                                                   | Access                    |
|--------|--------------------------------|------------------------------------------------------------------------------------------------------------|---------|-------------------------------------------------------------------------------------------------------|---------------------------------------------------|-----------------------------------------------------------|----------------------------------------------------------------------------------------------------|---------------------------|
| POST   | `/experiments`                 | Create a new quantum‑AI experiment record owned by the logged-in user.                                    | `201`   | Required fields missing, JSON malformed, or invalid field/status values.                              | Missing, invalid, or expired access token.        | n/a (record is always created under the current user).    | n/a                                                                                                | Authenticated             |
| GET    | `/experiments`                 | List all experiment records owned by the logged-in user, with optional `?status=` filter.                 | `200`   | Invalid query parameter value (e.g., unsupported status filter).                                      | Missing, invalid, or expired access token.        | n/a                                                       | n/a — returns empty `[]` with `200` if no matching records.                                       | Authenticated             |
| GET    | `/experiments/{experiment_id}` | Retrieve full details/status/results for a specific experiment record.                                    | `200`   | Invalid `experiment_id` format.                                                                      | Missing, invalid, or expired access token.        | (Reserved for future role rules; not used for ownership.) | No experiment with that ID visible to this user (does not exist or belongs to another researcher). | Authenticated, owner-only |
| PUT    | `/experiments/{experiment_id}` | Fully replace an existing experiment record owned by the logged-in user.                                 | `200`   | Required fields missing, JSON malformed, or invalid field/status values.                              | Missing, invalid, or expired access token.        | (Reserved for future role rules; not used for ownership.) | No experiment with that ID visible to this user.                                                 | Authenticated, owner-only |
| PATCH  | `/experiments/{experiment_id}` | Partially update an experiment’s status (worked/failed/needs-follow-up), parameters, or recorded results. | `200`   | Empty body, JSON malformed, invalid values, or disallowed status transitions (if you enforce any).    | Missing, invalid, or expired access token.        | (Reserved for future role rules; not used for ownership.) | No experiment with that ID visible to this user.                                                 | Authenticated, owner-only |
| DELETE | `/experiments/{experiment_id}` | Permanently delete an experiment record owned by the logged-in user.                                     | `204`   | Invalid `experiment_id` format.                                                                      | Missing, invalid, or expired access token.        | (Reserved for future role rules; not used for ownership.) | No experiment with that ID visible to this user.                                                 | Authenticated, owner-only |

## Future Extensions

This project intentionally focuses on a minimal, well‑designed REST backend for quantum‑AI experiment records. However, the API design leaves room for several natural extensions:

- **Admin and lab roles:** Promote selected users to lab admins who can view or manage experiment records for a whole research group. The `/users/{user_id}` endpoints become true admin‑only operations, with real `403 Forbidden` responses when non‑admins attempt cross‑user access.
- **Experiment tagging and search:** Add tags (e.g., algorithm family, hardware backend, dataset) and support filtered queries such as `/experiments?status=worked&tag=qaoa`.
- **Result metrics and analytics:** Store structured result metrics (fidelity, energy, success probability) and provide summary endpoints like `/analytics/experiments` for trends over time.
- **Versioning of experiment runs:** Allow multiple runs per experiment record (e.g., different hyperparameters or circuits), modeled as a nested resource such as `/experiments/{experiment_id}/runs`.
- **Collaboration and sharing:** Introduce optional sharing controls so researchers can mark specific experiments as shared-with-team while keeping others private, with access control enforced at the endpoint level.