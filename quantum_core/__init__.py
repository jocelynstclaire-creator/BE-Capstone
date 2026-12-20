import os
from dotenv import load_dotenv
from flask import Flask

load_dotenv()

from config import CONFIG_MAP, DevelopmentConfig
from .extensions import db, migrate

def create_app(config_name=None):
    
    app = Flask(__name__)

    env_name = (config_name or os.environ.get("FLASK_ENV") or "development").lower()
    config_cls = CONFIG_MAP.get(env_name, DevelopmentConfig)
    app.config.from_object(config_cls)

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models # noqa: F401

    from .auth.routes import auth_bp
    from .experiments.routes import experiments_bp
    from .core.routes import core_bp
    from .users.routes import users_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(experiments_bp)
    app.register_blueprint(core_bp)
    app.register_blueprint(users_bp)

    version = app.config.setdefault("APP_VERSION", "0.1.0")
    if not app.config.get("TESTING"):
        app.logger.info(
            "Starting quantum_core | env=%s | version=%s",
            env_name,
            version,
        )

    from .cli import create_admin_command
    app.cli.add_command(create_admin_command)

    from .errors import _error

    @app.errorhandler(400)
    def handle_bad_request(err):
        return _error("BAD_REQUEST", "The request could not be understood or was invalid.", 400)

    @app.errorhandler(401)
    def handle_unauthorized(err):
        return _error("UNAUTHORIZED", "Authentication is required to access this resource.", 401)

    @app.errorhandler(403)
    def handle_forbidden(err):
        return _error("FORBIDDEN", "You do not have permission to access this resource.", 403)

    @app.errorhandler(404)
    def handle_not_found(err):
        return _error("NOT_FOUND", "Resource not found.", 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(err):
        return _error("METHOD_NOT_ALLOWED", "HTTP method not allowed on this endpoint.", 405)

    @app.errorhandler(500)
    def handle_internal_server_error(err):
        return _error("INTERNAL_SERVER_ERROR", "An unexpected error occurred on the server.", 500)

    return app