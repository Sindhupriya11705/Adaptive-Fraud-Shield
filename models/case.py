"""Fraud case management model for analyst workflow."""
from datetime import datetime
from extensions import db


class Case(db.Model):
    __tablename__ = 'cases'

    id = db.Column(db.Integer, primary_key=True)
    case_number = db.Column(db.String(20), unique=True, nullable=False)
    transaction_id = db.Column(db.String(36), index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.String(30), default='open')
    # open, under_investigation, resolved, false_positive, escalated
    priority = db.Column(db.String(20), default='medium')  # low, medium, high, critical
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    risk_score = db.Column(db.Float)
    findings = db.Column(db.Text)
    resolution = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)

    # Relationships
    suspect = db.relationship('User', foreign_keys=[user_id], backref='cases_as_suspect')
    analyst = db.relationship('User', foreign_keys=[assigned_to], backref='assigned_cases')

    def __repr__(self):
        return f'<Case {self.case_number} [{self.status}]>'

    def to_dict(self):
        return {
            'id': self.id,
            'case_number': self.case_number,
            'transaction_id': self.transaction_id,
            'user_id': self.user_id,
            'assigned_to': self.assigned_to,
            'status': self.status,
            'priority': self.priority,
            'title': self.title,
            'description': self.description,
            'risk_score': self.risk_score,
            'findings': self.findings,
            'resolution': self.resolution,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None
        }
