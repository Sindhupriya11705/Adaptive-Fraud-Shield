"""Behavioral profiling model - learns and stores user spending patterns."""
from datetime import datetime
from extensions import db


class BehaviorProfile(db.Model):
    __tablename__ = 'behavior_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)

    # Spending patterns
    avg_transaction_amount = db.Column(db.Float, default=0.0)
    max_transaction_amount = db.Column(db.Float, default=0.0)
    min_transaction_amount = db.Column(db.Float, default=0.0)
    total_transactions = db.Column(db.Integer, default=0)
    total_spent = db.Column(db.Float, default=0.0)
    std_deviation_amount = db.Column(db.Float, default=0.0)

    # Merchant patterns (JSON strings)
    favorite_merchants = db.Column(db.Text, default='{}')  # {merchant: count}
    merchant_categories = db.Column(db.Text, default='{}')  # {category: count}

    # Time patterns
    avg_transaction_hour = db.Column(db.Float, default=12.0)
    common_hours = db.Column(db.Text, default='[]')  # [hour1, hour2, ...]
    common_days = db.Column(db.Text, default='[]')  # [day1, day2, ...]
    avg_transactions_per_day = db.Column(db.Float, default=0.0)

    # Location patterns
    common_countries = db.Column(db.Text, default='[]')
    common_cities = db.Column(db.Text, default='[]')
    common_ips = db.Column(db.Text, default='[]')

    # Device patterns
    known_devices = db.Column(db.Text, default='[]')
    primary_device = db.Column(db.String(20))

    # Payment patterns
    common_payment_types = db.Column(db.Text, default='{}')

    # Velocity
    avg_daily_transactions = db.Column(db.Float, default=0.0)
    max_daily_transactions = db.Column(db.Integer, default=0)
    avg_daily_amount = db.Column(db.Float, default=0.0)

    # Adaptive learning
    false_positive_count = db.Column(db.Integer, default=0)
    approved_suspicious_count = db.Column(db.Integer, default=0)
    risk_tolerance = db.Column(db.Float, default=1.0)  # multiplier for risk threshold

    # Timestamps
    last_transaction_at = db.Column(db.DateTime)
    profile_updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<BehaviorProfile user_id={self.user_id} avg=${self.avg_transaction_amount:.2f}>'

    def to_dict(self):
        return {
            'user_id': self.user_id,
            'avg_transaction_amount': round(self.avg_transaction_amount, 2),
            'max_transaction_amount': round(self.max_transaction_amount, 2),
            'total_transactions': self.total_transactions,
            'total_spent': round(self.total_spent, 2),
            'favorite_merchants': self.favorite_merchants,
            'common_countries': self.common_countries,
            'common_cities': self.common_cities,
            'known_devices': self.known_devices,
            'avg_daily_transactions': round(self.avg_daily_transactions, 2),
            'risk_tolerance': self.risk_tolerance,
            'profile_updated_at': self.profile_updated_at.isoformat() if self.profile_updated_at else None
        }
