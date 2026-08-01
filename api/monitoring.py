"""Real-time monitoring and live transaction stream routes."""
import json
import random
import time
from datetime import datetime
from threading import Thread, Event
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from extensions import db, socketio
from models.transaction import Transaction
from models.user import User
from services.transaction_service import TransactionService
from utils.security import admin_required
from utils.helpers import generate_random_transaction

monitoring_bp = Blueprint('monitoring', __name__, url_prefix='/monitoring')

# Global monitoring state
monitoring_active = Event()
monitoring_thread = None
monitoring_stats = {
    'transactions_per_sec': 0,
    'avg_response_time': 0,
    'total_processed': 0,
    'blocked': 0,
    'approved': 0,
    'otp_pending': 0,
    'start_time': None
}


@monitoring_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    return render_template('monitoring/dashboard.html', stats=monitoring_stats)


@monitoring_bp.route('/api/start', methods=['POST'])
@login_required
@admin_required
def start_monitoring():
    global monitoring_thread, monitoring_stats

    if monitoring_active.is_set():
        return jsonify({'status': 'already_running'})

    monitoring_active.set()
    monitoring_stats = {
        'transactions_per_sec': 0,
        'avg_response_time': 0,
        'total_processed': 0,
        'blocked': 0,
        'approved': 0,
        'otp_pending': 0,
        'start_time': datetime.utcnow().isoformat()
    }

    monitoring_thread = Thread(target=_monitoring_loop, daemon=True)
    monitoring_thread.start()

    return jsonify({'status': 'started'})


@monitoring_bp.route('/api/stop', methods=['POST'])
@login_required
@admin_required
def stop_monitoring():
    monitoring_active.clear()
    return jsonify({'status': 'stopped', 'stats': monitoring_stats})


@monitoring_bp.route('/api/status')
@login_required
@admin_required
def monitoring_status():
    return jsonify({
        'active': monitoring_active.is_set(),
        'stats': monitoring_stats
    })


def _monitoring_loop():
    """Background loop that generates and processes transactions."""
    from app import app

    with app.app_context():
        customers = User.query.filter_by(role='customer').all()
        if not customers:
            monitoring_active.clear()
            return

        while monitoring_active.is_set():
            try:
                start = time.time()

                # Pick a random customer
                user = random.choice(customers)
                make_suspicious = random.random() < 0.15  # 15% suspicious
                txn_data = generate_random_transaction(user.id, make_suspicious)

                result = TransactionService.initiate_transaction(user.id, txn_data)

                elapsed = time.time() - start
                status = result.get('status', 'error')

                # Update stats
                monitoring_stats['total_processed'] += 1
                if status == 'approved':
                    monitoring_stats['approved'] += 1
                elif status == 'blocked':
                    monitoring_stats['blocked'] += 1
                elif status == 'otp_required':
                    monitoring_stats['otp_pending'] += 1

                monitoring_stats['avg_response_time'] = round(
                    (monitoring_stats['avg_response_time'] * (monitoring_stats['total_processed'] - 1) +
                     elapsed * 1000) / monitoring_stats['total_processed'], 1
                )
                monitoring_stats['transactions_per_sec'] = round(
                    monitoring_stats['total_processed'] /
                    max(1, (datetime.utcnow() - datetime.fromisoformat(
                        monitoring_stats['start_time'])).total_seconds()), 2
                )

                # Emit live transaction via WebSocket
                txn = Transaction.query.filter_by(
                    transaction_id=result.get('transaction_id')
                ).first()

                if txn:
                    socketio.emit('live_transaction', {
                        'transaction': txn.to_dict(),
                        'stats': monitoring_stats
                    }, room='admin_room')

                # Wait 2 seconds between transactions
                time.sleep(2)

            except Exception as e:
                print(f"Monitoring error: {e}")
                time.sleep(2)


# SocketIO event handlers
@socketio.on('join_admin')
def handle_join_admin():
    from flask_socketio import join_room
    join_room('admin_room')


@socketio.on('join_user')
def handle_join_user(data):
    from flask_socketio import join_room
    user_id = data.get('user_id')
    if user_id:
        join_room(f'user_{user_id}')


@socketio.on('disconnect')
def handle_disconnect():
    pass
