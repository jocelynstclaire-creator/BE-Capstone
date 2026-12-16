from datetime import datetime, timedelta, timezone
import jwt
from flask import Blueprint, current_app, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from ..extensions import db
from ..models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _error(code: str, message: str, status: int):
    return jsonify({"code": code, "message": message}), status


@auth_bp.get("/ping")
def ping():
    return "auth ok", 200


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return _error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    raw_username = data.get("username")
    raw_password = data.get("password")

    if raw_username is None or not isinstance(raw_username, str):
        return _error("USERNAME_REQUIRED", "Username is required.", 400)

    username = raw_username.strip()
    if not username:
        return _error("USERNAME_REQUIRED", "Username cannot be blank.", 400)

    if raw_password is None or not isinstance(raw_password, str) or raw_password == "":
        return _error("PASSWORD_REQUIRED", "Password is required.", 400)

    if len(username) < 3:
        return _error("USERNAME_TOO_SHORT", "Username must be at least 3 characters long.", 400)

    if len(username) > 32:
        return _error("USERNAME_TOO_LONG", "Username must be at most 32 characters long.", 400)

    if len(raw_password) < 8:
        return _error("PASSWORD_TOO_SHORT", "Password must be at least 8 characters long.", 400)

    if len(raw_password) > 128:
        return _error("PASSWORD_TOO_LONG", "Password must be at most 128 characters long.", 400)

    existing_user = User.query.filter_by(username=username).first()
    if existing_user is not None:
        return _error("USERNAME_TAKEN", "That username is already taken.", 409)

    user = User(
        username=username,
        password_hash=generate_password_hash(raw_password),
        role="researcher",
    )
    db.session.add(user)
    db.session.commit()

    created_at = user.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    else:
        created_at = created_at.astimezone(timezone.utc)
    created_at_iso = created_at.isoformat().replace("+00:00", "Z")

    return (
        jsonify(
            {
                "id": user.id,
                "username": user.username,
                "role": user.role,
                "created_at": created_at_iso,
            }
        ),
        201,
    )

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return _error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    raw_username = data.get("username")
    raw_password = data.get("password")

    if raw_username is None or not isinstance(raw_username, str) or not raw_username.strip():
        return _error("USERNAME_REQUIRED", "Username is required.", 400)

    if raw_password is None or not isinstance(raw_password, str) or raw_password == "":
        return _error("PASSWORD_REQUIRED", "Password is required.", 400)

    username = raw_username.strip()
    user = User.query.filter_by(username=username).first()

    if user is None or not check_password_hash(user.password_hash, raw_password):
        return _error("INVALID_CREDENTIALS", "Invalid username or password.", 401)

    now = datetime.now(timezone.utc)
    expires_seconds = int(current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", 3600))
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "iat": now,
        "exp": now + timedelta(seconds=expires_seconds),
    }

    secret_key = current_app.config["JWT_SECRET_KEY"]
    access_token = jwt.encode(payload, secret_key, algorithm="HS256")

    return (
        jsonify(
            {
                "access_token": access_token,
                "token_type": "Bearer",
                "expires_in": expires_seconds,
            }
        ),
        200,
    )