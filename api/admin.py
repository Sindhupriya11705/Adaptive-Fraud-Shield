"""Admin dashboard routes with full system management."""
import json
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, jsonify, send_file
from flask_login import login_required, current_user
from extensions import db
from models.user import User
from models.transaction import Transaction
from models.alert import Alert
from models.risk_score import RiskScore
from models.audit_log import AuditLog
from models.case import Case
from services.transaction_service import TransactionService
from services.alert_service import AlertService
from services.ml_model import fraud_ml_model
from utils.security import admin_required
from utils.helpers import get_risk_label
from utils.export import export_transactions_pdf, export_transactions_csv, export_transactions_excel

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    stats = TransactionService.get_transaction_stats()

    total_users = User.query.filter_by(role='customer').count()
    high_risk_users = User.query.filter(User.risk_level.in_(['high', 'critical'])).count()
    frozen_accounts = User.query.filter_by(is_frozen=True).count()

    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())

    live_alerts = Alert.query.filter(
        Alert.created_at >= today_start
    ).order_by(Alert.created_at.desc()).limit(20).all()

    recent_transactions = Transaction.query.order_by(
        Transaction.created_at.desc()
    ).limit(15).all()

    # Chart data: last 7 days transactions
    chart_data = {}
    for i in range(7):
        day = today - timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = day_start + timedelta(days=1)
        approved = Transaction.query.filter(
            Transaction.created_at >= day_start,
            Transaction.created_at < day_end,
            Transaction.status == 'approved'
        ).count()
        blocked = Transaction.query.filter(
            Transaction.created_at >= day_start,
            Transaction.created_at < day_end,
            Transaction.status == 'blocked'
        ).count()
        chart_data[day.strftime('%Y-%m-%d')] = {'approved': approved, 'blocked': blocked}

    # Risk distribution
    risk_dist = {
        'low': Transaction.query.filter(Transaction.risk_score <= 30).count(),
        'medium': Transaction.query.filter(Transaction.risk_score > 30, Transaction.risk_score <= 60).count(),
        'high': Transaction.query.filter(Transaction.risk_score > 60, Transaction.risk_score <= 80).count(),
        'critical': Transaction.query.filter(Transaction.risk_score > 80).count()
    }

    # Fraud by country (heatmap data)
    country_fraud = db.session.query(
        Transaction.country, db.func.count(Transaction.id)
    ).filter(Transaction.risk_score > 60).group_by(Transaction.country).all()
    fraud_heatmap = {c: n for c, n in country_fraud if c}

    open_cases = Case.query.filter(Case.status.in_(['open', 'under_investigation'])).count()

    return render_template('admin/dashboard.html',
                           stats=stats,
                           total_users=total_users,
                           high_risk_users=high_risk_users,
                           frozen_accounts=frozen_accounts,
                           live_alerts=live_alerts,
                           recent_transactions=recent_transactions,
                           chart_data=json.dumps(chart_data),
                           risk_dist=json.dumps(risk_dist),
                           fraud_heatmap=json.dumps(fraud_heatmap),
                           open_cases=open_cases)


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    users_page = User.query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template('admin/users.html', users=users_page)


@admin_bp.route('/transactions')
@login_required
@admin_required
def transactions():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    risk = request.args.get('risk', '')

    query = Transaction.query
    if status:
        query = query.filter_by(status=status)
    if risk == 'high':
        query = query.filter(Transaction.risk_score > 60)

    txns = query.order_by(Transaction.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template('admin/transactions.html',
                           transactions=txns, status_filter=status, risk_filter=risk)


@admin_bp.route('/transaction/<transaction_id>')
@login_required
@admin_required
def transaction_detail(transaction_id):
    txn = Transaction.query.filter_by(transaction_id=transaction_id).first_or_404()
    risk_factors = json.loads(txn.risk_factors) if txn.risk_factors else []
    risk_record = RiskScore.query.filter_by(transaction_id=transaction_id).first()
    user = User.query.get(txn.user_id)
    return render_template('admin/transaction_detail.html',
                           transaction=txn, risk_factors=risk_factors,
                           risk_record=risk_record, user=user)


@admin_bp.route('/audit-logs')
@login_required
@admin_required
def audit_logs():
    page = request.args.get('page', 1, type=int)
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).paginate(
        page=page, per_page=30, error_out=False
    )
    return render_template('admin/audit_logs.html', logs=logs)


@admin_bp.route('/reports')
@login_required
@admin_required
def reports():
    return render_template('admin/reports.html')


@admin_bp.route('/export/<format_type>')
@login_required
@admin_required
def export(format_type):
    transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(500).all()
    txn_dicts = [t.to_dict() for t in transactions]

    if format_type == 'pdf':
        buffer = export_transactions_pdf(txn_dicts)
        return send_file(buffer, mimetype='application/pdf',
                         as_attachment=True, download_name='fraud_report.pdf')
    elif format_type == 'csv':
        buffer = export_transactions_csv(txn_dicts)
        return send_file(
            __import__('io').BytesIO(buffer.getvalue().encode()),
            mimetype='text/csv',
            as_attachment=True, download_name='fraud_report.csv'
        )
    elif format_type == 'excel':
        buffer = export_transactions_excel(txn_dicts)
        return send_file(buffer,
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                         as_attachment=True, download_name='fraud_report.xlsx')

    return jsonify({'error': 'Invalid format'}), 400


@admin_bp.route('/api/stats')
@login_required
@admin_required
def api_stats():
    stats = TransactionService.get_transaction_stats()
    stats['total_users'] = User.query.filter_by(role='customer').count()
    stats['high_risk_users'] = User.query.filter(User.risk_level.in_(['high', 'critical'])).count()
    return jsonify(stats)


@admin_bp.route('/api/simulate', methods=['POST'])
@login_required
@admin_required
def simulate():
    data = request.get_json()
    count = min(int(data.get('count', 100)), 5000)
    user_id = data.get('user_id')

    if not user_id:
        users = User.query.filter_by(role='customer').all()
        if not users:
            return jsonify({'error': 'No customers found'}), 400
        import random
        user_id = random.choice(users).id

    result = TransactionService.simulate_transactions(user_id, count)
    return jsonify(result)


@admin_bp.route('/api/train-model', methods=['POST'])
@login_required
@admin_required
def train_model():
    df, labels = fraud_ml_model.generate_training_data(num_samples=5000)
    result = fraud_ml_model.train(df, labels)
    return jsonify(result)


@admin_bp.route('/api/toggle-user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    data = request.get_json()
    action = data.get('action')

    if action == 'freeze':
        user.is_frozen = True
        user.risk_level = 'critical'
    elif action == 'unfreeze':
        user.is_frozen = False
        user.risk_level = 'low'
    elif action == 'activate':
        user.is_active = True
        user.failed_login_attempts = 0
    elif action == 'deactivate':
        user.is_active = False

    db.session.commit()
    return jsonify({'status': 'success', 'message': f'User {action}d successfully'})


@admin_bp.route('/api/live-transactions')
@login_required
@admin_required
def live_transactions():
    limit = request.args.get('limit', 20, type=int)
    transactions = Transaction.query.order_by(
        Transaction.created_at.desc()
    ).limit(limit).all()
    return jsonify([t.to_dict() for t in transactions])
