"""Transaction model for tracking all payment activities."""
from datetime import datetime
from extensions import db


class Transaction(db.Model):
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    transaction_id = db.Column(db.String(36), unique=True, nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default='USD')
    merchant = db.Column(db.String(100), nullable=False)
    merchant_category = db.Column(db.String(50))
    payment_type = db.Column(db.String(20), default='card')  # card, bank_transfer, wallet, upi
    card_last_four = db.Column(db.String(4))

    # Location data
    country = db.Column(db.String(50))
    city = db.Column(db.String(50))
    ip_address = db.Column(db.String(45))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)

    # Device data
    device_type = db.Column(db.String(20))  # mobile, desktop, tablet
    device_id = db.Column(db.String(100))
    browser = db.Column(db.String(50))
    os = db.Column(db.String(50))

    # Risk assessment
    risk_score = db.Column(db.Float, default=0.0)
    fraud_probability = db.Column(db.Float, default=0.0)
    risk_factors = db.Column(db.Text)  # JSON string of risk factors
    is_fraudulent = db.Column(db.Boolean, default=False)

    # Status
    status = db.Column(db.String(20), default='pending')
    # pending, approved, blocked, held, otp_required, otp_verified, cancelled
    decision = db.Column(db.String(20))  # auto_approved, otp_verified, manually_approved, blocked
    decision_reason = db.Column(db.Text)

    # OTP
    otp_required = db.Column(db.Boolean, default=False)
    otp_verified = db.Column(db.Boolean, default=False)

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    processed_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)

    # Analyst review
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    review_notes = db.Column(db.Text)

    def __repr__(self):
        return f'<Transaction {self.transaction_id} ${self.amount} [{self.status}]>'

    def to_dict(self):
        return {
            'id': self.id,
            'transaction_id': self.transaction_id,
            'user_id': self.user_id,
            'amount': self.amount,
            'currency': self.currency,
            'merchant': self.merchant,
            'merchant_category': self.merchant_category,
            'payment_type': self.payment_type,
            'country': self.country,
            'city': self.city,
            'ip_address': self.ip_address,
            'device_type': self.device_type,
            'risk_score': self.risk_score,
            'fraud_probability': self.fraud_probability,
            'risk_factors': self.risk_factors,
            'is_fraudulent': self.is_fraudulent,
            'status': self.status,
            'decision': self.decision,
            'decision_reason': self.decision_reason,
            'otp_required': self.otp_required,
            'otp_verified': self.otp_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }
