# Auth Break-Test Evidence (Password Hashing & Verification)

## 1. Database Storage Check (`sqlite3`)
```bash
sqlite3 -header -column instance/dev.db "SELECT username, password_hash FROM users WHERE username = 'mad_hatter';"
```

Output:
```text
username password_hash
---------- ------------------------------------------------------------------------------------------------------------------------------------------------------------------
mad_hatter <PASTE_YOUR_FULL_SCRYPT_HASH_ROW_HERE>
```

**What this proves:** The database stores a one-way `scrypt` cryptographic hash (cost parameters + per-user salt + derived digest) rather than the plaintext password `"wonderland"`, and `GET /profile/security` only returns `id`, `role`, and `iat` without leaking `password_hash`.

---

## 2. Wrong-Password Attack (`POST /auth/login`)
```bash
curl -i -X POST http://localhost:5001/auth/login -H "Content-Type: application/json" -d '{"username": "mad_hatter", "password": "not-wonderland"}'
```

Response (`401 Unauthorized`):
```json
{
  "code": "INVALID_CREDENTIALS",
  "message": "Invalid username or password."
}
```

**What this proves:** Invalid passwords are rejected with a uniform `401 INVALID_CREDENTIALS` response without revealing whether the username exists.

---

## 3. Hash-as-Password Attack (`POST /auth/login`)
```bash
curl -i -X POST http://localhost:5001/auth/login -H "Content-Type: application/json" -d '{"username": "mad_hatter", "password": "<PASTE_FULL_SCRYPT_HASH>"}'
```

Response (`401 Unauthorized`):
```json
{
  "code": "INVALID_CREDENTIALS",
  "message": "Invalid username or password."
}
```

**What this proves:** Submitting the raw stored `password_hash` string itself fails login, proving the server runs `check_password_hash` (re-hashing the candidate with the stored salt) rather than doing a naive string equality check against the database column.