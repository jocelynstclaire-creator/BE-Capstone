from flask import Blueprint, jsonify

core_bp = Blueprint('core', __name__)

@core_bp.get('/health')
def health_check():
    return jsonify({"status": "ok", "service": "quantum_core"}), 200