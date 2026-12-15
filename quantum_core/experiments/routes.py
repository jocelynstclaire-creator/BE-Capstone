from flask import Blueprint

experiments_bp = Blueprint('experiments', __name__, url_prefix='/experiments')

@experiments_bp.get('/ping')
def ping():
    return 'experiments ok'