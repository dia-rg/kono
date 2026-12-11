from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from flask_jwt_extended import JWTManager
from os import environ
from .config import Config
from flask_cors import CORS
from datetime import timedelta
# from .utils import db
import sys

from .routes import *


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    CORS(app, supports_credentials=True)

    JWT_SECRET = environ.get('JWT_SECRET_KEY')
    if not JWT_SECRET or len(JWT_SECRET) < 32:
        sys.exit('FATAL: JWT_SECRET_KEY must be set and at least 32 chars')
    app.config['JWT_SECRET_KEY'] = JWT_SECRET

    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=5)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(minutes=120)

    jwt = JWTManager(app)

    # Error handlers
    @app.errorhandler(HTTPException)
    def handle_http_error(error):

        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": error.name.upper().replace(" ", "_"),
                "message": error.description,
                "details": None
            }
        }), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception(error)

        # todo: add database logging here

        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred, check error log.",
                "details": None
            }
        }), 500

    # @jwt.token_in_blocklist_loader
    # def check_revoked_token(jwt_header, jwt_payload):
    #     jti = jwt_payload["jti"]
    #     sql = "s_check_revoked_token"
    #     params = [jti]
    #     results = db.get_json_str_from_db(sql, params)
    #
    #     return results is not None

    # Other app configurations

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(client_bp)
    app.register_blueprint(user_m2m_bp)
    app.register_blueprint(proofing_bp)
    app.register_blueprint(authenticator_bp)
    app.register_blueprint(sms_bp)
    app.register_blueprint(user_bp)

    return app
