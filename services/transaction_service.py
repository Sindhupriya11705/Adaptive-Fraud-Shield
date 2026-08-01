"""
Transaction service - orchestrates the pre-transaction fraud prevention flow.
This is the core integration point between all services.
"""
import json
import random
from datetime import datetime, timedelta
from extensions import db, socketio
from models.transaction import Transaction
from models.user import User
from models.otp import OTP
from models.audit_log import AuditLog
from services.fraud_engine import FraudEngine
from services.behavior_service import BehaviorService
from services.alert_service import AlertService
from services.ml_model import fraud_ml_model
from utils.security import generate_transaction_id, generate_otp
from utils.helpers import generate_random_transaction, safe_json_loads


class TransactionService:
    """Orchestrates the complete pre-transaction fraud prevention workflow."""

    @staticmethod
    def initiate_transaction(user_id, transaction_data):
        """
        Main entry point: Initiate a transaction with pre-authorization fraud analysis.
        Money is NOT deducted. Instead, the transaction is analyzed first.
        """
        user = User.query.get(user_id)
        if not user:
            return {'status': 'error', 'message': 'User not found'}

        if user.is_frozen:
            return {'status': 'error', 'message': 'Account is frozen. Contact support.'}

        amount = float(transaction_data.get('amount', 0))
        if amount <= 0:
            return {'status': 'error', 'message': 'Invalid amount'}

        if amount > user.balance:
            return {'status': 'error', 'message': 'Insufficient balance'}

        # Create pending transaction (money NOT deducted yet)
        txn_id = generate_transaction_id()
        transaction = Transaction(
            user_id=user_id,
            transaction_id=txn_id,
            amount=amount,
            currency=transaction_data.get('currency', 'USD'),
            merchant=transaction_data.get('merchant', 'Unknown'),
            merchant_category=transaction_data.get('merchant_category', ''),
            payment_type=transaction_data.get('payment_type', 'credit_card'),
            card_last_four=user.card_number[-4:] if user.card_number else '0000',
            country=transaction_data.get('country', 'United States'),
            city=transaction_data.get('city', 'New York'),
            ip_address=transaction_data.get('ip_address', ''),
            device_type=transaction_data.get('device_type', 'desktop'),
            device_id=transaction_data.get('device_id', ''),
            browser=transaction_data.get('browser', 'Chrome'),
            os=transaction_data.get('os', 'Windows 11'),
            status='pending'
        )
        db.session.add(transaction)
        db.session.commit()

        # === PRE-TRANSACTION ANALYSIS ===
        # Step 1: Behavioral profiling analysis
        profile = BehaviorService.get_or_create_profile(user_id)
        profile_data = {
            'avg_amount': profile.avg_transaction_amount,
            'std_amount': profile.std_deviation_amount,
            'known_devices': safe_json_loads(profile.known_devices, []),
            'known_countries': safe_json_loads(profile.common_countries, [])
        }

        # Augment transaction data with profile comparison flags
        transaction_data['is_new_device'] = transaction_data.get('device_type', '') not in profile_data['known_devices']
        transaction_data['is_new_country'] = transaction_data.get('country', '') not in profile_data['known_countries']
        transaction_data['hour'] = transaction_data.get('hour', datetime.utcnow().hour)

        # Count recent transactions for velocity
        five_min_ago = datetime.utcnow() - timedelta(minutes=5)
        velocity = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.created_at >= five_min_ago
        ).count()
        transaction_data['velocity_count'] = velocity

        # Step 2: Rule-based fraud engine analysis
        analysis = FraudEngine.analyze_transaction(transaction_data, user_id)

        # Step 3: ML model prediction
        ml_probability = fraud_ml_model.predict(transaction_data, profile_data)
        analysis['ml_probability'] = round(ml_probability, 4)

        # Blend rule-based and ML scores (70% rules, 30% ML)
        blended_score = (analysis['overall_score'] * 0.7) + (ml_probability * 100 * 0.3)
        blended_score = min(100, max(0, blended_score))
        analysis['overall_score'] = round(blended_score, 2)

        # Re-determine action with blended score
        if blended_score <= 30:
            analysis['action'] = 'approve'
            analysis['risk_level'] = 'low'
        elif blended_score <= 60:
            analysis['action'] = 'otp_verification'
            analysis['risk_level'] = 'medium'
        elif blended_score <= 80:
            analysis['action'] = 'hold'
            analysis['risk_level'] = 'high'
        else:
            analysis['action'] = 'block'
            analysis['risk_level'] = 'critical'

        # Step 4: Save risk score
        FraudEngine.save_risk_score(user_id, txn_id, analysis)

        # Step 5: Update transaction with analysis
        transaction.risk_score = analysis['overall_score']
        transaction.fraud_probability = ml_probability
        transaction.risk_factors = json.dumps(analysis['risk_factors'])
        transaction.processed_at = datetime.utcnow()

        # Step 6: Execute decision
        result = TransactionService._execute_decision(transaction, analysis, user)

        # Step 7: Create alert
        AlertService.create_fraud_alert(user_id, txn_id, analysis['overall_score'], analysis['risk_factors'])

        # Step 8: Log audit trail
        TransactionService._audit_log(user_id, transaction, analysis)

        # Step 9: Emit real-time update
        socketio.emit('transaction_update', {
            'transaction': transaction.to_dict(),
            'analysis': {
                'risk_score': analysis['overall_score'],
                'risk_level': analysis['risk_level'],
                'action': analysis['action'],
                'risk_factors': analysis['risk_factors'],
                'contributions': analysis['contribution_percentages']
            }
        }, room='admin_room')

        result['transaction_id'] = txn_id
        result['analysis'] = analysis

        return result

    @staticmethod
    def _execute_decision(transaction, analysis, user):
        """Execute the fraud prevention decision."""
        action = analysis['action']

        if action == 'approve':
            # Auto-approve: deduct money
            transaction.status = 'approved'
            transaction.decision = 'auto_approved'
            transaction.decision_reason = 'Low risk score - automatically approved'
            transaction.completed_at = datetime.utcnow()
            user.balance -= transaction.amount
            db.session.commit()

            # Update behavior profile
            BehaviorService.update_after_transaction(user.id, transaction)

            return {
                'status': 'approved',
                'message': 'Transaction approved successfully',
                'new_balance': user.balance
            }

        elif action == 'otp_verification':
            # Medium risk: require OTP
            transaction.status = 'otp_required'
            transaction.otp_required = True
            transaction.decision = 'otp_required'
            transaction.decision_reason = 'Medium risk - OTP verification required'

            # Generate OTP
            otp_code = generate_otp()
            otp = OTP(
                user_id=user.id,
                transaction_id=transaction.transaction_id,
                otp_code=otp_code,
                otp_type='transaction',
                expires_at=datetime.utcnow() + timedelta(minutes=5)
            )
            db.session.add(otp)
            db.session.commit()

            return {
                'status': 'otp_required',
                'message': 'OTP verification required. Check your registered device.',
                'otp_hint': otp_code,  # In production, send via SMS/email only
                'expires_in': 300
            }

        elif action == 'hold':
            # High risk: hold transaction
            transaction.status = 'held'
            transaction.decision = 'held_for_review'
            transaction.decision_reason = 'High risk - transaction held for security verification'
            db.session.commit()

            return {
                'status': 'held',
                'message': 'Transaction held for security verification. Please verify your identity.'
            }

        else:
            # Critical risk: block
            transaction.status = 'blocked'
            transaction.decision = 'blocked'
            transaction.decision_reason = 'Critical risk score - transaction blocked for security'
            transaction.is_fraudulent = True
            db.session.commit()

            # Check if we should freeze the account
            recent_blocks = Transaction.query.filter(
                Transaction.user_id == user.id,
                Transaction.status == 'blocked',
                Transaction.created_at >= datetime.utcnow() - timedelta(hours=1)
            ).count()

            if recent_blocks >= 3:
                user.is_frozen = True
                user.risk_level = 'critical'
                db.session.commit()

                AlertService.create_alert(
                    user_id=user.id,
                    alert_type='account_frozen',
                    title='Account Frozen',
                    message='Your account has been frozen due to multiple blocked transactions.',
                    severity='critical'
                )

            return {
                'status': 'blocked',
                'message': 'Transaction blocked due to suspicious activity. Account security team notified.'
            }

    @staticmethod
    def verify_otp(transaction_id, otp_code, user_id):
        """Verify OTP for a held transaction."""
        transaction = Transaction.query.filter_by(
            transaction_id=transaction_id, user_id=user_id
        ).first()

        if not transaction:
            return {'status': 'error', 'message': 'Transaction not found'}

        if transaction.status != 'otp_required':
            return {'status': 'error', 'message': 'Transaction does not require OTP'}

        otp = OTP.query.filter_by(
            transaction_id=transaction_id,
            user_id=user_id,
            is_used=False
        ).order_by(OTP.created_at.desc()).first()

        if not otp:
            return {'status': 'error', 'message': 'No active OTP found'}

        if not otp.is_valid:
            otp.is_expired = True
            db.session.commit()
            return {'status': 'error', 'message': 'OTP has expired. Please request a new one.'}

        otp.attempts += 1

        if otp.otp_code != otp_code:
            if otp.attempts >= otp.max_attempts:
                otp.is_expired = True
                transaction.status = 'blocked'
                transaction.decision = 'blocked'
                transaction.decision_reason = 'Maximum OTP attempts exceeded'
                db.session.commit()
                return {'status': 'error', 'message': 'Maximum OTP attempts exceeded. Transaction blocked.'}
            db.session.commit()
            return {
                'status': 'error',
                'message': f'Invalid OTP. {otp.max_attempts - otp.attempts} attempts remaining.'
            }

        # OTP verified - approve transaction
        otp.is_used = True
        otp.used_at = datetime.utcnow()
        transaction.status = 'approved'
        transaction.otp_verified = True
        transaction.decision = 'otp_verified'
        transaction.decision_reason = 'Transaction approved after OTP verification'
        transaction.completed_at = datetime.utcnow()

        user = User.query.get(user_id)
        user.balance -= transaction.amount
        db.session.commit()

        # Update behavior profile
        BehaviorService.update_after_transaction(user_id, transaction)

        # Adaptive learning: user approved a suspicious transaction
        BehaviorService.adapt_from_approval(user_id)

        return {
            'status': 'approved',
            'message': 'OTP verified. Transaction approved successfully.',
            'new_balance': user.balance
        }

    @staticmethod
    def approve_held_transaction(transaction_id, analyst_id, notes=''):
        """Analyst manually approves a held transaction."""
        transaction = Transaction.query.filter_by(transaction_id=transaction_id).first()
        if not transaction:
            return {'status': 'error', 'message': 'Transaction not found'}

        if transaction.status != 'held':
            return {'status': 'error', 'message': 'Transaction is not in held status'}

        user = User.query.get(transaction.user_id)
        transaction.status = 'approved'
        transaction.decision = 'manually_approved'
        transaction.decision_reason = f'Manually approved by analyst. Notes: {notes}'
        transaction.reviewed_by = analyst_id
        transaction.review_notes = notes
        transaction.completed_at = datetime.utcnow()
        user.balance -= transaction.amount
        db.session.commit()

        BehaviorService.update_after_transaction(user.id, transaction)
        BehaviorService.adapt_from_approval(user.id)

        return {'status': 'approved', 'message': 'Transaction manually approved'}

    @staticmethod
    def reject_held_transaction(transaction_id, analyst_id, notes=''):
        """Analyst rejects a held transaction."""
        transaction = Transaction.query.filter_by(transaction_id=transaction_id).first()
        if not transaction:
            return {'status': 'error', 'message': 'Transaction not found'}

        transaction.status = 'blocked'
        transaction.decision = 'manually_blocked'
        transaction.decision_reason = f'Rejected by analyst. Notes: {notes}'
        transaction.reviewed_by = analyst_id
        transaction.review_notes = notes
        db.session.commit()

        return {'status': 'blocked', 'message': 'Transaction rejected'}

    @staticmethod
    def cancel_transaction(transaction_id, user_id):
        """Customer cancels a pending/OTP transaction."""
        transaction = Transaction.query.filter_by(
            transaction_id=transaction_id, user_id=user_id
        ).first()

        if not transaction:
            return {'status': 'error', 'message': 'Transaction not found'}

        if transaction.status in ('approved', 'blocked'):
            return {'status': 'error', 'message': 'Cannot cancel this transaction'}

        transaction.status = 'cancelled'
        transaction.decision = 'user_cancelled'
        transaction.decision_reason = 'Cancelled by user'
        db.session.commit()

        return {'status': 'cancelled', 'message': 'Transaction cancelled'}

    @staticmethod
    def resend_otp(transaction_id, user_id):
        """Resend OTP for a transaction."""
        transaction = Transaction.query.filter_by(
            transaction_id=transaction_id, user_id=user_id, status='otp_required'
        ).first()

        if not transaction:
            return {'status': 'error', 'message': 'Transaction not found or OTP not required'}

        # Expire old OTPs
        OTP.query.filter_by(
            transaction_id=transaction_id, is_used=False
        ).update({'is_expired': True})

        # Generate new OTP
        otp_code = generate_otp()
        otp = OTP(
            user_id=user_id,
            transaction_id=transaction_id,
            otp_code=otp_code,
            otp_type='transaction',
            expires_at=datetime.utcnow() + timedelta(minutes=5)
        )
        db.session.add(otp)
        db.session.commit()

        return {
            'status': 'success',
            'message': 'New OTP sent to your registered device',
            'otp_hint': otp_code,
            'expires_in': 300
        }

    @staticmethod
    def simulate_transactions(user_id, count=100, fraud_ratio=0.1):
        """Generate simulated transactions for demo/testing."""
        results = {'approved': 0, 'blocked': 0, 'otp_required': 0, 'held': 0}

        for i in range(count):
            make_suspicious = random.random() < fraud_ratio
            txn_data = generate_random_transaction(user_id, make_suspicious)

            result = TransactionService.initiate_transaction(user_id, txn_data)
            status = result.get('status', 'error')
            if status in results:
                results[status] += 1

        return {
            'total': count,
            'results': results,
            'message': f'Simulated {count} transactions successfully'
        }

    @staticmethod
    def get_transaction_stats(user_id=None):
        """Get transaction statistics for dashboard."""
        query = Transaction.query
        if user_id:
            query = query.filter_by(user_id=user_id)

        today = datetime.utcnow().date()
        today_start = datetime.combine(today, datetime.min.time())

        total = query.count()
        today_count = query.filter(Transaction.created_at >= today_start).count()
        approved = query.filter_by(status='approved').count()
        blocked = query.filter_by(status='blocked').count()
        held = query.filter_by(status='held').count()
        otp_pending = query.filter_by(status='otp_required').count()

        today_blocked = query.filter(
            Transaction.created_at >= today_start,
            Transaction.status == 'blocked'
        ).count()

        avg_risk = db.session.query(db.func.avg(Transaction.risk_score)).filter(
            Transaction.created_at >= today_start
        ).scalar() or 0

        return {
            'total': total,
            'today': today_count,
            'approved': approved,
            'blocked': blocked,
            'held': held,
            'otp_pending': otp_pending,
            'today_blocked': today_blocked,
            'avg_risk_score': round(float(avg_risk), 1),
            'fraud_prevention_rate': round(blocked / total * 100, 1) if total > 0 else 0
        }

    @staticmethod
    def _audit_log(user_id, transaction, analysis):
        """Create audit log entry for the transaction."""
        log = AuditLog(
            user_id=user_id,
            action='transaction_initiated',
            resource_type='transaction',
            resource_id=transaction.transaction_id,
            details=json.dumps({
                'amount': transaction.amount,
                'merchant': transaction.merchant,
                'risk_score': analysis['overall_score'],
                'action': analysis['action']
            }),
            decision=analysis['action'],
            reason=json.dumps(analysis['risk_factors'][:3]) if analysis['risk_factors'] else ''
        )
        db.session.add(log)
        db.session.commit()
