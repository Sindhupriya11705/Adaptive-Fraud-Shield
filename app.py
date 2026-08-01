"""
Adaptive FraudShield - AI-Based Behavioral Fraud Prevention System
Main application entry point.

Usage:
    python app.py

Default accounts (created on first run):
    Admin:    admin / admin123
    Customer: john / pass123
    Analyst:  analyst / analyst123
"""
import os
import logging
from datetime import datetime
from flask import Flask, redirect, url_for, render_template
from flask_login import current_user

from config import config_by_name
from extensions import db, login_manager, mail, socketio, csrf

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/app.log', mode='a')
    ]
)
logger = logging.getLogger('FraudShield')


def create_app(config_name='development'):
    """Application factory pattern."""
    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name['default']))

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*", async_mode='threading')

    # User loader for Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        from models.user import User
        return User.query.get(int(user_id))

    # Register blueprints
    from api.auth import auth_bp
    from api.customer import customer_bp
    from api.admin import admin_bp
    from api.analyst import analyst_bp
    from api.monitoring import monitoring_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(analyst_bp)
    app.register_blueprint(monitoring_bp)

    # Exempt AJAX endpoints from CSRF where needed
    csrf.exempt(monitoring_bp)

    # Root route
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            role_routes = {
                'admin': 'admin.dashboard',
                'customer': 'customer.dashboard',
                'analyst': 'analyst.dashboard'
            }
            return redirect(url_for(role_routes.get(current_user.role, 'customer.dashboard')))
        return redirect(url_for('auth.login'))

    # Error handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return render_template('errors/404.html'), 500

    # Template context
    @app.context_processor
    def inject_globals():
        return {
            'app_name': 'FraudShield',
            'current_year': datetime.utcnow().year
        }

    # Create database tables
    with app.app_context():
        db.create_all()
        _seed_demo_data(app)

    logger.info("FraudShield application initialized successfully")
    return app


def _seed_demo_data(app):
    """Create demo users on first run."""
    from models.user import User
    from models.behavior_profile import BehaviorProfile
    from utils.security import hash_password, generate_account_number, generate_card_number, generate_card_expiry

    if User.query.first() is not None:
        return

    logger.info("Seeding demo data...")

    demo_users = [
        {
            'username': 'admin',
            'email': 'admin@fraudshield.com',
            'password': 'admin123',
            'first_name': 'System',
            'last_name': 'Admin',
            'role': 'admin',
            'balance': 999999.99,
            'phone': '+1-555-0100'
        },
        {
            'username': 'john',
            'email': 'john@example.com',
            'password': 'pass123',
            'first_name': 'John',
            'last_name': 'Doe',
            'role': 'customer',
            'balance': 15000.00,
            'phone': '+1-555-0101'
        },
        {
            'username': 'jane',
            'email': 'jane@example.com',
            'password': 'pass123',
            'first_name': 'Jane',
            'last_name': 'Smith',
            'role': 'customer',
            'balance': 25000.00,
            'phone': '+1-555-0102'
        },
        {
            'username': 'bob',
            'email': 'bob@example.com',
            'password': 'pass123',
            'first_name': 'Bob',
            'last_name': 'Wilson',
            'role': 'customer',
            'balance': 8000.00,
            'phone': '+1-555-0103'
        },
        {
            'username': 'analyst',
            'email': 'analyst@fraudshield.com',
            'password': 'analyst123',
            'first_name': 'Sarah',
            'last_name': 'Johnson',
            'role': 'analyst',
            'balance': 0,
            'phone': '+1-555-0104'
        }
    ]

    for data in demo_users:
        user = User(
            username=data['username'],
            email=data['email'],
            password_hash=hash_password(data['password']),
            first_name=data['first_name'],
            last_name=data['last_name'],
            role=data['role'],
            balance=data['balance'],
            phone=data['phone'],
            is_active=True,
            is_verified=True,
            account_number=generate_account_number(),
            card_number=generate_card_number(),
            card_expiry=generate_card_expiry()
        )
        db.session.add(user)

    db.session.commit()

    # Create behavior profiles for customers
    customers = User.query.filter_by(role='customer').all()
    for customer in customers:
        profile = BehaviorProfile(user_id=customer.id)
        db.session.add(profile)

    db.session.commit()
    logger.info(f"Created {len(demo_users)} demo users")


# Create the app instance
app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    # Ensure log directory exists
    os.makedirs('logs', exist_ok=True)
    os.makedirs('uploads', exist_ok=True)
    os.makedirs('models', exist_ok=True)

    print("\n" + "=" * 60)
    print("  ADAPTIVE FRAUDSHIELD")
    print("  AI-Based Behavioral Fraud Prevention System")
    print("=" * 60)
    print(f"\n  Server:  http://127.0.0.1:5000")
    print(f"\n  Demo Accounts:")
    print(f"    Admin:    admin / admin123")
    print(f"    Customer: john / pass123")
    print(f"    Analyst:  analyst / analyst123")
    print("\n" + "=" * 60 + "\n")

    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
