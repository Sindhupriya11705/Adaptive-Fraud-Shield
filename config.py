"""
Configuration module for Adaptive FraudShield.
Contains all application settings, security configs, and environment variables.
"""
import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Flask Core
    SECRET_KEY = os.environ.get('SECRET_KEY', 'fraud-shield-secret-key-change-in-production-2024')

    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', f'sqlite:///{os.path.join(basedir, "database.db")}')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session
    SESSION_TYPE = 'filesystem'
    PERMANENT_SESSION_LIFETIME = 3600  # 1 hour

    # Mail (simulated)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@fraudshield.com')

    # OTP
    OTP_EXPIRY_SECONDS = 300  # 5 minutes
    OTP_LENGTH = 6
    MAX_OTP_ATTEMPTS = 3

    # Risk Thresholds
    RISK_LOW_MAX = 30
    RISK_MEDIUM_MAX = 60
    RISK_HIGH_MAX = 80
    # 81-100 = Critical

    # Transaction Limits
    MAX_TRANSACTION_AMOUNT = 50000.0
    VELOCITY_WINDOW_MINUTES = 5
    VELOCITY_MAX_TRANSACTIONS = 5

    # ML Model
    MODEL_PATH = os.path.join(basedir, 'models', 'fraud_model.h5')
    SCALER_PATH = os.path.join(basedir, 'models', 'scaler.pkl')
    MODEL_RETRAIN_INTERVAL = 86400  # 24 hours

    # File Upload
    UPLOAD_FOLDER = os.path.join(basedir, 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

    # Logging
    LOG_FILE = os.path.join(basedir, 'logs', 'app.log')
    LOG_LEVEL = 'INFO'

    # WebSocket
    SOCKETIO_ASYNC_MODE = 'threading'

    # CSRF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600


class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    SECRET_KEY = os.environ.get('SECRET_KEY', os.urandom(32).hex())


class TestingConfig(Config):
    DEBUG = True
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
