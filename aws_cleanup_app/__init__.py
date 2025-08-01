import os
import logging
from flask import Flask
from flask_login import LoginManager

from aws_cleanup_app.config import Config
from aws_cleanup_app.controllers.arn_controller import arn_bp
from aws_cleanup_app.controllers.cleanup_controller import cleanup_bp
from aws_cleanup_app.controllers.api_controller import api_bp
from aws_cleanup_app.controllers.main_controller import main_bp
from aws_cleanup_app.controllers.credentials_controller import cred_bp
from aws_cleanup_app.controllers.logs_controller import logs_bp
from aws_cleanup_app.controllers.auth_controller import auth_bp
from aws_cleanup_app.models.auth import auth_manager

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return auth_manager.get_user(user_id)
    
    # Configure logging
    if not app.debug:
        logging.basicConfig(level=logging.INFO)
    else:
        logging.basicConfig(level=logging.DEBUG)
    
    # Register blueprints
    app.register_blueprint(auth_bp)  # Register auth blueprint first
    app.register_blueprint(main_bp)
    app.register_blueprint(arn_bp)
    app.register_blueprint(cleanup_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(cred_bp)
    app.register_blueprint(logs_bp)
    
    return app
