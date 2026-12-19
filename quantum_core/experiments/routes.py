from flask import Blueprint
from ..auth.decorators import require_auth

experiments_bp = Blueprint('experiments', __name__, url_prefix='/experiments')

@experiments_bp.get('/ping')
@require_auth
def ping():
    return 'experiments ok', 200