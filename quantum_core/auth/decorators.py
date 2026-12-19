from functools import wraps
import jwt
from flask import current_app, g, jsonify, request

def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"code": "UNAUTHORIZED", "message": "Missing or invalid token."}), 401

        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
            )
            g.current_user_id = int(payload["sub"])
            g.current_user_role = payload.get("role")
        except Exception:
            return jsonify({"code": "UNAUTHORIZED", "message": "Invalid or expired token."}), 401

        return fn(*args, **kwargs)

    return wrapper