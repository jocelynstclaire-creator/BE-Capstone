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
            g.current_token_iat = payload.get("iat")
        except jwt.ExpiredSignatureError:
            return jsonify({"code": "TOKEN_EXPIRED", "message": "Access token has expired; please log in again."}), 401
        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
            return jsonify({"code": "INVALID_TOKEN", "message": "Access token is invalid or malformed."}), 401

        return fn(*args, **kwargs)

    return wrapper