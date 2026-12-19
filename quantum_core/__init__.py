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

    return app