"""Alert model for fraud notifications."""
from datetime import datetime
from extensions import db


class Alert(db.Model):
    __tablename__ = 'alerts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    transaction_id = db.Column(db.String(36), index=True)
    alert_type = db.Column(db.String(30), nullable=False)
    # types: fraud_detected, high_risk, otp_required, account_frozen, suspicious_activity,
    #        velocity_exceeded, location_anomaly, device_anomaly, amount_anomaly
    severity = db.Column(db.String(20), default='medium')  # low, medium, high, critical
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    risk_score = db.Column(db.Float)
    is_read = db.Column(db.Boolean, default=False)
    is_dismissed = db.Column(db.Boolean, default=False)
    channel = db.Column(db.String(20), default='browser')  # browser, email, sms
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    read_at = db.Column(db.DateTime)

    def __repr__(self):
        return f'<Alert {self.alert_type} severity={self.severity}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'transaction_id': self.transaction_id,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'title': self.title,
            'message': self.message,
            'risk_score': self.risk_score,
            'is_read': self.is_read,
            'channel': self.channel,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
