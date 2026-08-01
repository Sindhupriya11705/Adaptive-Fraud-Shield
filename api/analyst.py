"""Fraud analyst dashboard and case management routes."""
import json
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from extensions import db
from models.user import User
from models.transaction import Transaction
from models.case import Case
from models.alert import Alert
from models.risk_score import RiskScore
from services.transaction_service import TransactionService
from services.behavior_service import BehaviorService
from utils.security import analyst_required, generate_case_number
from utils.helpers import safe_json_loads

analyst_bp = Blueprint('analyst', __name__, url_prefix='/analyst')


@analyst_bp.route('/dashboard')
@login_required
@analyst_required
def dashboard():
    # Case statistics
    open_cases = Case.query.filter_by(status='open').count()
    investigating = Case.query.filter_by(status='under_investigation').count()
    resolved_today = Case.query.filter(
        Case.status == 'resolved',
        Case.resolved_at >= datetime.utcnow().date()
    ).count()
    false_positives = Case.query.filter_by(status='false_positive').count()

    # My assigned cases
    my_cases = Case.query.filter_by(
        assigned_to=current_user.id
    ).filter(Case.status.in_(['open', 'under_investigation'])).order_by(
        Case.created_at.desc()
    ).all()

    # High risk transactions needing review
    held_transactions = Transaction.query.filter_by(
        status='held'
    ).order_by(Transaction.created_at.desc()).limit(20).all()

    # Recent alerts
    recent_alerts = Alert.query.filter(
        Alert.severity.in_(['high', 'critical'])
    ).order_by(Alert.created_at.desc()).limit(15).all()

    # All cases
    all_cases = Case.query.order_by(Case.created_at.desc()).limit(30).all()

    return render_template('analyst/dashboard.html',
                           open_cases=open_cases,
                           investigating=investigating,
                           resolved_today=resolved_today,
                           false_positives=false_positives,
                           my_cases=my_cases,
                           held_transactions=held_transactions,
                           recent_alerts=recent_alerts,
                           all_cases=all_cases)


@analyst_bp.route('/case/create', methods=['POST'])
@login_required
@analyst_required
def create_case():
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    user_id = data.get('user_id')
    title = data.get('title', 'Fraud Investigation')
    description = data.get('description', '')
    priority = data.get('priority', 'medium')

    txn = Transaction.query.filter_by(transaction_id=transaction_id).first() if transaction_id else None

    case = Case(
        case_number=generate_case_number(),
        transaction_id=transaction_id,
        user_id=user_id or (txn.user_id if txn else current_user.id),
        assigned_to=current_user.id,
        status='open',
        priority=priority,
        title=title,
        description=description,
        risk_score=txn.risk_score if txn else 0
    )
    db.session.add(case)
    db.session.commit()

    return jsonify({'status': 'success', 'case_number': case.case_number})


@analyst_bp.route('/case/<int:case_id>', methods=['GET'])
@login_required
@analyst_required
def case_detail(case_id):
    case = Case.query.get_or_404(case_id)
    suspect = User.query.get(case.user_id)
    transaction = Transaction.query.filter_by(
        transaction_id=case.transaction_id
    ).first() if case.transaction_id else None
    risk_factors = safe_json_loads(transaction.risk_factors, []) if transaction else []
    profile = BehaviorService.get_or_create_profile(case.user_id)

    return render_template('analyst/case_detail.html',
                           case=case, suspect=suspect,
                           transaction=transaction,
                           risk_factors=risk_factors,
                           profile=profile)


@analyst_bp.route('/case/<int:case_id>/update', methods=['POST'])
@login_required
@analyst_required
def update_case(case_id):
    case = Case.query.get_or_404(case_id)
    data = request.get_json()

    if 'status' in data:
        case.status = data['status']
        if data['status'] in ('resolved', 'false_positive'):
            case.resolved_at = datetime.utcnow()
    if 'findings' in data:
        case.findings = data['findings']
    if 'resolution' in data:
        case.resolution = data['resolution']
    if 'priority' in data:
        case.priority = data['priority']

    case.updated_at = datetime.utcnow()
    db.session.commit()

    # If false positive, update adaptive learning
    if data.get('status') == 'false_positive':
        BehaviorService.mark_false_positive(case.user_id)

    return jsonify({'status': 'success', 'message': 'Case updated'})


@analyst_bp.route('/approve-transaction', methods=['POST'])
@login_required
@analyst_required
def approve_transaction():
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    notes = data.get('notes', '')
    result = TransactionService.approve_held_transaction(
        transaction_id, current_user.id, notes
    )
    return jsonify(result)


@analyst_bp.route('/reject-transaction', methods=['POST'])
@login_required
@analyst_required
def reject_transaction():
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    notes = data.get('notes', '')
    result = TransactionService.reject_held_transaction(
        transaction_id, current_user.id, notes
    )
    return jsonify(result)


@analyst_bp.route('/api/held-transactions')
@login_required
@analyst_required
def held_transactions():
    txns = Transaction.query.filter_by(status='held').order_by(
        Transaction.created_at.desc()
    ).all()
    return jsonify([t.to_dict() for t in txns])


@analyst_bp.route('/api/cases')
@login_required
@analyst_required
def cases_list():
    status = request.args.get('status', '')
    query = Case.query
    if status:
        query = query.filter_by(status=status)
    cases = query.order_by(Case.created_at.desc()).all()
    return jsonify([c.to_dict() for c in cases])


@analyst_bp.route('/api/user-risk/<int:user_id>')
@login_required
@analyst_required
def user_risk_history(user_id):
    scores = RiskScore.query.filter_by(user_id=user_id).order_by(
        RiskScore.created_at.desc()
    ).limit(50).all()
    return jsonify([s.to_dict() for s in scores])
