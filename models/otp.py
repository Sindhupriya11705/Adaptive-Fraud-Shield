"""OTP model for transaction verification."""
from datetime import datetime
from extensions import db


class OTP(db.Model):
    __tablename__ = 'otps'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    transaction_id = db.Column(db.String(36), index=True)
    otp_code = db.Column(db.String(10), nullable=False)
    otp_type = db.Column(db.String(20), default='transaction')  # transaction, login, verification
    is_used = db.Column(db.Boolean, default=False)
    is_expired = db.Column(db.Boolean, default=False)
    attempts = db.Column(db.Integer, default=0)
    max_attempts = db.Column(db.Integer, default=3)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    used_at = db.Column(db.DateTime)

    def __repr__(self):
        return f'<OTP user={self.user_id} type={self.otp_type}>'

    @property
    def is_valid(self):
        return (not self.is_used and
                not self.is_expired and
                self.attempts < self.max_attempts and
                datetime.utcnow() < self.expires_at)

    def to_dict(self):
        return {
            'id': self.id,
            'transaction_id': self.transaction_id,
            'otp_type': self.otp_type,
            'is_used': self.is_used,
            'attempts': self.attempts,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
