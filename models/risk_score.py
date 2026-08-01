"""Risk score history model."""
from datetime import datetime
from extensions import db


class RiskScore(db.Model):
    __tablename__ = 'risk_scores'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    transaction_id = db.Column(db.String(36), index=True)
    overall_score = db.Column(db.Float, nullable=False)

    # Individual risk components
    amount_score = db.Column(db.Float, default=0.0)
    location_score = db.Column(db.Float, default=0.0)
    device_score = db.Column(db.Float, default=0.0)
    merchant_score = db.Column(db.Float, default=0.0)
    velocity_score = db.Column(db.Float, default=0.0)
    frequency_score = db.Column(db.Float, default=0.0)
    time_score = db.Column(db.Float, default=0.0)
    country_score = db.Column(db.Float, default=0.0)
    ip_score = db.Column(db.Float, default=0.0)
    behavior_score = db.Column(db.Float, default=0.0)

    # ML prediction
    ml_prediction = db.Column(db.Float)
    model_version = db.Column(db.String(20))

    # Decision
    risk_level = db.Column(db.String(20))  # low, medium, high, critical
    action_taken = db.Column(db.String(30))  # approved, otp, held, blocked

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<RiskScore {self.overall_score:.1f} [{self.risk_level}]>'

    def to_dict(self):
        return {
            'id': self.id,
            'transaction_id': self.transaction_id,
            'overall_score': round(self.overall_score, 2),
            'amount_score': round(self.amount_score, 2),
            'location_score': round(self.location_score, 2),
            'device_score': round(self.device_score, 2),
            'merchant_score': round(self.merchant_score, 2),
            'velocity_score': round(self.velocity_score, 2),
            'frequency_score': round(self.frequency_score, 2),
            'time_score': round(self.time_score, 2),
            'country_score': round(self.country_score, 2),
            'ip_score': round(self.ip_score, 2),
            'behavior_score': round(self.behavior_score, 2),
            'ml_prediction': round(self.ml_prediction, 4) if self.ml_prediction else None,
            'risk_level': self.risk_level,
            'action_taken': self.action_taken,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
