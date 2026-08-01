"""Device tracking model."""
from datetime import datetime
from extensions import db


class Device(db.Model):
    __tablename__ = 'devices'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    device_id = db.Column(db.String(100), nullable=False)
    device_type = db.Column(db.String(20))  # mobile, desktop, tablet
    browser = db.Column(db.String(50))
    os = db.Column(db.String(50))
    is_trusted = db.Column(db.Boolean, default=False)
    first_seen = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    usage_count = db.Column(db.Integer, default=1)

    def __repr__(self):
        return f'<Device {self.device_type} user={self.user_id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'device_type': self.device_type,
            'browser': self.browser,
            'os': self.os,
            'is_trusted': self.is_trusted,
            'first_seen': self.first_seen.isoformat() if self.first_seen else None,
            'last_seen': self.last_seen.isoformat() if self.last_seen else None,
            'usage_count': self.usage_count
        }
