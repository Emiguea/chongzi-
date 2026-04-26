from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS

from app.config import config

db = SQLAlchemy()
migrate = Migrate()


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    CORS(app, supports_credentials=True)
    
    db.init_app(app)
    migrate.init_app(app, db)

    from app.routes.diagnosis import diagnosis as diagnosis_blueprint
    app.register_blueprint(diagnosis_blueprint, url_prefix='/api/diagnosis')

    from app.routes.gps import gps as gps_blueprint
    app.register_blueprint(gps_blueprint, url_prefix='/api/gps')

    from app.routes.model import model as model_blueprint
    app.register_blueprint(model_blueprint, url_prefix='/api/model')

    from app.routes.pesticide import pesticide as pesticide_blueprint
    app.register_blueprint(pesticide_blueprint, url_prefix='/api/pesticide')

    from app.routes.sync import sync as sync_blueprint
    app.register_blueprint(sync_blueprint, url_prefix='/api/sync')

    return app
