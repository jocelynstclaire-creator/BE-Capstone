# Authentication & Registration Contract

## `POST /auth/register`
Creates a new researcher account (`role` always defaults to `"researcher"` on the server).

### Request Body (`application/json`)
```json
{
  "username": "mad_hatter",
  "password": "wonderland"
}
```

### Validation Rules
* **JSON Body:** Must be a valid JSON object (`400` `INVALID_JSON` if missing, malformed, or not an object).
* **`username`:** Required, trimmed of leading/trailing whitespace, `3–32` characters (`400` `USERNAME_REQUIRED`, `USERNAME_TOO_SHORT`, `USERNAME_TOO_LONG`).
* **`password`:** Required, `8–128` characters, leading/trailing spaces preserved (`400` `PASSWORD_REQUIRED`, `PASSWORD_TOO_SHORT`, `PASSWORD_TOO_LONG`).
* **Uniqueness:** Must not match an existing `username` (`409` `USERNAME_TAKEN`).

### Responses
* **`201 Created`:**
  ```json
  {
    "id": 1,
    "username": "alice",
    "role": "researcher",
    "created_at": "2026-12-16T15:59:00.000000Z"
  }
  ```
* **Error Shape (`400` / `409`):**
  ```json
  {
    "code": "ERROR_CODE",
    "message": "Human-readable explanation."
  }
  ```

  ## Password Security Audit
  - Verified `POST /auth/register` stores one-way `scrypt:` hashes via `werkzeug.security.generate_password_hash` (never plaintext).
  - Verified `werkzeug.security.check_password_hash` returns `True` for matching passwords and `False` for mismatches.
  - Confirmed zero legacy/pre-hash user rows exist in users.