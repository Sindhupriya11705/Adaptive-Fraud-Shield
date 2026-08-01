"""Audit log model for tracking all system actions."""
from datetime import datetime
from extensions import db


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    action = db.Column(db.String(50), nullable=False)
    # actions: login, logout, transaction_initiated, transaction_approved, transaction_blocked,
    #          otp_generated, otp_verified, profile_updated, case_opened, case_resolved,
    #          alert_created, settings_changed, export_generated
    resource_type = db.Column(db.String(30))  # user, transaction, case, alert
    resource_id = db.Column(db.String(36))
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(255))
    decision = db.Column(db.String(20))
    reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f'<AuditLog {self.action} user={self.user_id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'resource_type': self.resource_type,
            'resource_id': self.resource_id,
            'details': self.details,
            'ip_address': self.ip_address,
            'decision': self.decision,
            'reason': self.reason,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
