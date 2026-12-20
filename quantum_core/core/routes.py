from flask import Blueprint, jsonify

core_bp = Blueprint('core', __name__)

@core_bp.get('/health')
def health_check():
    return jsonify({"status": "ok", "service": "quantum_core"}), 200

# @core_bp.get("/boom")
# def boom():
    # raise RuntimeError("Intentional test crash")
    # TOGGLE ON/OFF by commenting (hashes) to test 500 error
    # Run using 'FLASK_DEBUG=0 flask run --port 5001' (reset to normal when off)