from flask import jsonify

def _error(code: str, message: str, status: int):
    return jsonify({"code": code, "message": message,}), status