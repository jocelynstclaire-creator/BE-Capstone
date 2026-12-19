from datetime import timezone
from flask import Blueprint, current_app, g, jsonify, request
from ..auth.decorators import require_auth
from ..extensions import db
from ..models import User

users_bp = Blueprint("users", __name__)

def _format_utc(dt):
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def _error(code, message, status_code):
    return jsonify({"code": code, "message": message}), status_code


@users_bp.route("/profile", methods=["GET"])
@require_auth
def get_profile():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return jsonify({"code": "NOT_FOUND", "message": "User not found."}), 404

    return (
        jsonify(
            {
                "id": user.id,
                "username": user.username,
                "role": user.role,
                "created_at": _format_utc(user.created_at),
            }
        ),
        200,
    )

@users_bp.route("/profile", methods=["PATCH"])
@require_auth
def update_profile():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return _error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    raw_username = data.get("username")
    if raw_username is None or not isinstance(raw_username, str):
        return _error("USERNAME_REQUIRED", "Username is required.", 400)

    new_username = raw_username.strip()
    if not new_username:
        return _error("USERNAME_REQUIRED", "Username cannot be blank.", 400)

    if len(new_username) < 3:
        return _error("USERNAME_TOO_SHORT", "Username must be at least 3 characters long.", 400)

    if len(new_username) > 32:
        return _error("USERNAME_TOO_LONG", "Username must be at most 32 characters long.", 400)

    existing_user = User.query.filter(
        User.username == new_username,
        User.id != g.current_user_id,
    ).first()
    if existing_user is not None:
        return _error("USERNAME_TAKEN", "That username is already taken.", 409)

    user = db.session.get(User, g.current_user_id)
    if user is None:
        return _error("NOT_FOUND", "User not found.", 404)

    user.username = new_username
    db.session.commit()

    return (
        jsonify(
            {
                "id": user.id,
                "username": user.username,
                "role": user.role,
                "created_at": _format_utc(user.created_at),
            }
        ),
        200,
    )
@users_bp.route("/profile/security", methods=["GET"])
@require_auth
def get_profile_security():
    if not (current_app.config.get("DEBUG") or current_app.config.get("ENV") == "development"):
        return _error("NOT FOUND", "Endpoint available in development mode only.", 404)

    return (
        jsonify(
            {
                "id": g.current_user_id,
                "role": g.current_user_role,
                "iat": g.current_token_iat,
            }
        ),
        200,
    )

@users_bp.route("/admin/panel", methods=["GET"])
@require_auth
def admin_panel():
    if g.current_user_role != "admin":
        return _error("FORBIDDEN", "Admin role is required to access this resource.", 403)

    return (
        jsonify(
            {
                "status": "ok",
                "panel": "quantum_core_admin",
                "admin_user_id": g.current_user_id,
                "role": g.current_user_role,
            }
        ),
        200,
    )