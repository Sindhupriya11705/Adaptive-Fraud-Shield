"""Customer dashboard and transaction routes."""
import json
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from extensions import db
from models.transaction import Transaction
from models.alert import Alert
from models.behavior_profile import BehaviorProfile
from services.transaction_service import TransactionService
from services.behavior_service import BehaviorService
from services.alert_service import AlertService
from utils.security import role_required
from utils.helpers import safe_json_loads, get_risk_label, get_risk_color, MERCHANTS

customer_bp = Blueprint('customer', __name__, url_prefix='/customer')


@customer_bp.route('/dashboard')
@login_required
@role_required('customer')
def dashboard():
    profile = BehaviorService.get_or_create_profile(current_user.id)
    stats = TransactionService.get_transaction_stats(current_user.id)

    recent_transactions = Transaction.query.filter_by(
        user_id=current_user.id
    ).order_by(Transaction.created_at.desc()).limit(10).all()

    recent_alerts = AlertService.get_user_alerts(current_user.id, limit=5)
    unread_alerts = AlertService.get_unread_count(current_user.id)

    # Behavior data for charts
    spending_data = BehaviorService.get_spending_timeline(current_user.id, days=30)
    favorite_merchants = safe_json_loads(profile.favorite_merchants, {})
    merchant_categories = safe_json_loads(profile.merchant_categories, {})

    return render_template('customer/dashboard.html',
                           user=current_user,
                           profile=profile,
                           stats=stats,
                           recent_transactions=recent_transactions,
                           recent_alerts=recent_alerts,
                           unread_alerts=unread_alerts,
                           spending_data=json.dumps(spending_data),
                           favorite_merchants=json.dumps(favorite_merchants),
                           merchant_categories=json.dumps(merchant_categories),
                           merchants=list(MERCHANTS.keys()))


@customer_bp.route('/pay', methods=['POST'])
@login_required
@role_required('customer')
def initiate_payment():
    data = request.get_json() or request.form.to_dict()
    data['ip_address'] = request.remote_addr
    data['user_agent'] = request.headers.get('User-Agent', '')

    result = TransactionService.initiate_transaction(current_user.id, data)
    return jsonify(result)


@customer_bp.route('/verify-otp', methods=['POST'])
@login_required
@role_required('customer')
def verify_transaction_otp():
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    otp_code = data.get('otp_code', '').strip()

    result = TransactionService.verify_otp(transaction_id, otp_code, current_user.id)
    return jsonify(result)


@customer_bp.route('/resend-otp', methods=['POST'])
@login_required
@role_required('customer')
def resend_otp():
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    result = TransactionService.resend_otp(transaction_id, current_user.id)
    return jsonify(result)


@customer_bp.route('/cancel-transaction', methods=['POST'])
@login_required
@role_required('customer')
def cancel_transaction():
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    result = TransactionService.cancel_transaction(transaction_id, current_user.id)
    return jsonify(result)


@customer_bp.route('/transactions')
@login_required
@role_required('customer')
def transactions():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    status_filter = request.args.get('status', '')

    query = Transaction.query.filter_by(user_id=current_user.id)
    if status_filter:
        query = query.filter_by(status=status_filter)

    transactions_page = query.order_by(
        Transaction.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return render_template('customer/transactions.html',
                           transactions=transactions_page,
                           status_filter=status_filter)


@customer_bp.route('/transaction/<transaction_id>')
@login_required
@role_required('customer')
def transaction_detail(transaction_id):
    transaction = Transaction.query.filter_by(
        transaction_id=transaction_id, user_id=current_user.id
    ).first_or_404()

    risk_factors = safe_json_loads(transaction.risk_factors, [])
    return render_template('customer/transaction_detail.html',
                           transaction=transaction,
                           risk_factors=risk_factors)


@customer_bp.route('/behavior-profile')
@login_required
@role_required('customer')
def behavior_profile():
    profile = BehaviorService.get_or_create_profile(current_user.id)
    spending_data = BehaviorService.get_spending_timeline(current_user.id, days=30)

    return render_template('customer/behavior_profile.html',
                           profile=profile,
                           spending_data=json.dumps(spending_data))


@customer_bp.route('/alerts')
@login_required
@role_required('customer')
def alerts():
    user_alerts = AlertService.get_user_alerts(current_user.id, limit=50)
    return render_template('customer/alerts.html', alerts=user_alerts)


@customer_bp.route('/alerts/mark-read', methods=['POST'])
@login_required
@role_required('customer')
def mark_alert_read():
    data = request.get_json()
    alert_id = data.get('alert_id')
    if alert_id:
        AlertService.mark_as_read(alert_id, current_user.id)
    return jsonify({'status': 'success'})


@customer_bp.route('/alerts/mark-all-read', methods=['POST'])
@login_required
@role_required('customer')
def mark_all_alerts_read():
    AlertService.mark_all_read(current_user.id)
    return jsonify({'status': 'success'})


@customer_bp.route('/api/balance')
@login_required
@role_required('customer')
def get_balance():
    return jsonify({
        'balance': current_user.balance,
        'card_number': current_user.card_number,
        'card_expiry': current_user.card_expiry,
        'account_number': current_user.account_number
    })


@customer_bp.route('/api/spending-chart')
@login_required
@role_required('customer')
def spending_chart_data():
    days = request.args.get('days', 30, type=int)
    spending = BehaviorService.get_spending_timeline(current_user.id, days=days)
    return jsonify(spending)
