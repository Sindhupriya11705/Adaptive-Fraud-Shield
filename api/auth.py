"""Authentication routes: login, register, forgot password, OTP verification."""
import json
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models.user import User
from models.otp import OTP
from models.audit_log import AuditLog
from models.behavior_profile import BehaviorProfile
from utils.security import hash_password, verify_password, generate_otp, generate_account_number, \
    generate_card_number, generate_card_expiry

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(_get_dashboard_route(current_user.role)))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()

        if not user or not verify_password(password, user.password_hash):
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= 5:
                    user.is_active = False
                    flash('Account locked due to too many failed attempts. Contact admin.', 'danger')
                db.session.commit()
            flash('Invalid username or password.', 'danger')
            return render_template('auth/login.html')

        if not user.is_active:
            flash('Account is deactivated. Contact admin.', 'danger')
            return render_template('auth/login.html')

        # Successful login
        user.failed_login_attempts = 0
        user.last_login = datetime.utcnow()
        user.last_login_ip = request.remote_addr
        db.session.commit()

        login_user(user, remember=True)

        # Audit log
        log = AuditLog(
            user_id=user.id,
            action='login',
            resource_type='user',
            resource_id=str(user.id),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent', '')[:255]
        )
        db.session.add(log)
        db.session.commit()

        flash(f'Welcome back, {user.first_name}!', 'success')
        return redirect(url_for(_get_dashboard_route(user.role)))

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for(_get_dashboard_route(current_user.role)))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        phone = request.form.get('phone', '').strip()

        # Validation
        errors = []
        if not all([username, email, password, first_name, last_name]):
            errors.append('All fields are required.')
        if len(password) < 8:
            errors.append('Password must be at least 8 characters.')
        if password != confirm_password:
            errors.append('Passwords do not match.')
        if User.query.filter_by(username=username).first():
            errors.append('Username already exists.')
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('auth/register.html')

        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role='customer',
            is_verified=True,
            balance=10000.0,
            account_number=generate_account_number(),
            card_number=generate_card_number(),
            card_expiry=generate_card_expiry()
        )
        db.session.add(user)
        db.session.commit()

        # Create behavior profile
        profile = BehaviorProfile(user_id=user.id)
        db.session.add(profile)
        db.session.commit()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        user = User.query.filter_by(email=email).first()

        if user:
            otp_code = generate_otp()
            otp = OTP(
                user_id=user.id,
                otp_code=otp_code,
                otp_type='password_reset',
                expires_at=datetime.utcnow() + timedelta(minutes=10)
            )
            db.session.add(otp)
            db.session.commit()

            session['reset_user_id'] = user.id
            flash(f'OTP sent to your email. (Demo OTP: {otp_code})', 'info')
            return redirect(url_for('auth.verify_reset_otp'))

        flash('If this email exists, an OTP has been sent.', 'info')
        return redirect(url_for('auth.forgot_password'))

    return render_template('auth/forgot_password.html')


@auth_bp.route('/verify-reset-otp', methods=['GET', 'POST'])
def verify_reset_otp():
    user_id = session.get('reset_user_id')
    if not user_id:
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        otp_code = request.form.get('otp', '').strip()
        new_password = request.form.get('new_password', '')

        otp = OTP.query.filter_by(
            user_id=user_id, otp_type='password_reset', is_used=False
        ).order_by(OTP.created_at.desc()).first()

        if not otp or not otp.is_valid:
            flash('OTP expired. Request a new one.', 'danger')
            return redirect(url_for('auth.forgot_password'))

        if otp.otp_code != otp_code:
            otp.attempts += 1
            db.session.commit()
            flash('Invalid OTP.', 'danger')
            return render_template('auth/verify_reset_otp.html')

        if len(new_password) < 8:
            flash('Password must be at least 8 characters.', 'danger')
            return render_template('auth/verify_reset_otp.html')

        user = User.query.get(user_id)
        user.password_hash = hash_password(new_password)
        otp.is_used = True
        otp.used_at = datetime.utcnow()
        session.pop('reset_user_id', None)
        db.session.commit()

        flash('Password reset successful. Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/verify_reset_otp.html')


@auth_bp.route('/logout')
@login_required
def logout():
    log = AuditLog(
        user_id=current_user.id,
        action='logout',
        resource_type='user',
        resource_id=str(current_user.id),
        ip_address=request.remote_addr
    )
    db.session.add(log)
    db.session.commit()

    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


def _get_dashboard_route(role):
    routes = {
        'admin': 'admin.dashboard',
        'customer': 'customer.dashboard',
        'analyst': 'analyst.dashboard'
    }
    return routes.get(role, 'customer.dashboard')
