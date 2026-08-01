"""Alert service for fraud notifications across multiple channels."""
import json
from datetime import datetime
from extensions import db, socketio
from models.alert import Alert
from models.audit_log import AuditLog


class AlertService:
    """Manages fraud alerts across browser, email, and SMS channels."""

    @staticmethod
    def create_alert(user_id, alert_type, title, message, severity='medium',
                     transaction_id=None, risk_score=None, channel='browser'):
        """Create and dispatch a fraud alert."""
        alert = Alert(
            user_id=user_id,
            transaction_id=transaction_id,
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            risk_score=risk_score,
            channel=channel
        )
        db.session.add(alert)
        db.session.commit()

        # Emit real-time browser notification via WebSocket
        alert_data = alert.to_dict()
        socketio.emit('new_alert', alert_data, room=f'user_{user_id}')
        socketio.emit('admin_alert', alert_data, room='admin_room')

        # Log the alert creation
        AlertService._log_alert(user_id, alert)

        return alert

    @staticmethod
    def create_fraud_alert(user_id, transaction_id, risk_score, risk_factors):
        """Create a comprehensive fraud prevention alert."""
        if risk_score > 80:
            severity = 'critical'
            title = 'CRITICAL: Transaction Blocked'
            message = f'Transaction {transaction_id[:12]}... has been blocked due to critical risk (Score: {risk_score:.1f}). '
        elif risk_score > 60:
            severity = 'high'
            title = 'HIGH RISK: Transaction Held'
            message = f'Transaction {transaction_id[:12]}... requires additional verification (Score: {risk_score:.1f}). '
        elif risk_score > 30:
            severity = 'medium'
            title = 'MEDIUM RISK: OTP Required'
            message = f'Transaction {transaction_id[:12]}... requires OTP verification (Score: {risk_score:.1f}). '
        else:
            severity = 'low'
            title = 'Transaction Approved'
            message = f'Transaction {transaction_id[:12]}... has been approved (Score: {risk_score:.1f}). '

        # Add top risk factors to message
        if risk_factors:
            top_factors = risk_factors[:3]
            factor_details = '; '.join(f['factor'] for f in top_factors)
            message += f'Risk factors: {factor_details}'

        return AlertService.create_alert(
            user_id=user_id,
            alert_type='fraud_detected' if risk_score > 60 else 'suspicious_activity',
            title=title,
            message=message,
            severity=severity,
            transaction_id=transaction_id,
            risk_score=risk_score
        )

    @staticmethod
    def get_user_alerts(user_id, limit=50, unread_only=False):
        """Get alerts for a specific user."""
        query = Alert.query.filter_by(user_id=user_id)
        if unread_only:
            query = query.filter_by(is_read=False)
        return query.order_by(Alert.created_at.desc()).limit(limit).all()

    @staticmethod
    def get_all_alerts(limit=100):
        """Get all system alerts (admin view)."""
        return Alert.query.order_by(Alert.created_at.desc()).limit(limit).all()

    @staticmethod
    def mark_as_read(alert_id, user_id):
        """Mark an alert as read."""
        alert = Alert.query.filter_by(id=alert_id, user_id=user_id).first()
        if alert:
            alert.is_read = True
            alert.read_at = datetime.utcnow()
            db.session.commit()
        return alert

    @staticmethod
    def mark_all_read(user_id):
        """Mark all alerts as read for a user."""
        Alert.query.filter_by(user_id=user_id, is_read=False).update({
            'is_read': True,
            'read_at': datetime.utcnow()
        })
        db.session.commit()

    @staticmethod
    def get_unread_count(user_id):
        """Get count of unread alerts for a user."""
        return Alert.query.filter_by(user_id=user_id, is_read=False).count()

    @staticmethod
    def _log_alert(user_id, alert):
        """Log alert creation to audit log."""
        log = AuditLog(
            user_id=user_id,
            action='alert_created',
            resource_type='alert',
            resource_id=str(alert.id),
            details=json.dumps({
                'alert_type': alert.alert_type,
                'severity': alert.severity,
                'title': alert.title
            })
        )
        db.session.add(log)
        db.session.commit()

    @staticmethod
    def simulate_sms_alert(user_id, message):
        """Simulate SMS alert (logged but not actually sent)."""
        return AlertService.create_alert(
            user_id=user_id,
            alert_type='sms_notification',
            title='SMS Alert Sent',
            message=f'[SMS Simulation] {message}',
            severity='medium',
            channel='sms'
        )

    @staticmethod
    def simulate_email_alert(user_id, subject, body):
        """Simulate email alert."""
        return AlertService.create_alert(
            user_id=user_id,
            alert_type='email_notification',
            title=subject,
            message=body,
            severity='medium',
            channel='email'
        )
