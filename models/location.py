"""Location tracking model."""
from datetime import datetime
from extensions import db


class Location(db.Model):
    __tablename__ = 'locations'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    country = db.Column(db.String(50), nullable=False)
    city = db.Column(db.String(50))
    ip_address = db.Column(db.String(45))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    is_trusted = db.Column(db.Boolean, default=False)
    first_seen = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    usage_count = db.Column(db.Integer, default=1)

    def __repr__(self):
        return f'<Location {self.city}, {self.country}>'

    def to_dict(self):
        return {
            'id': self.id,
            'country': self.country,
            'city': self.city,
            'ip_address': self.ip_address,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'is_trusted': self.is_trusted,
            'usage_count': self.usage_count,
            'last_seen': self.last_seen.isoformat() if self.last_seen else None
        }
