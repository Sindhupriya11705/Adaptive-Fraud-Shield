"""
Core Fraud Prevention Engine - Pre-transaction analysis.
Analyzes transactions BEFORE payment authorization using 10 risk dimensions.
"""
import json
from datetime import datetime, timedelta
from extensions import db
from models.transaction import Transaction
from models.behavior_profile import BehaviorProfile
from models.risk_score import RiskScore
from utils.helpers import safe_json_loads, HIGH_RISK_COUNTRIES, SUSPICIOUS_HOURS
import numpy as np


class FraudEngine:
    """Pre-transaction fraud analysis engine with explainable AI."""

    # Weights for each risk dimension (sum = 1.0)
    WEIGHTS = {
        'amount': 0.15,
        'location': 0.12,
        'device': 0.10,
        'merchant': 0.08,
        'velocity': 0.12,
        'frequency': 0.08,
        'time': 0.08,
        'country': 0.10,
        'ip': 0.07,
        'behavior': 0.10
    }

    @staticmethod
    def analyze_transaction(transaction_data, user_id):
        """
        Perform comprehensive pre-transaction analysis.
        Returns risk_score (0-100), risk_factors, and recommended action.
        """
        profile = BehaviorProfile.query.filter_by(user_id=user_id).first()

        # Calculate individual risk scores (each 0-100)
        scores = {
            'amount': FraudEngine._analyze_amount(transaction_data, profile),
            'location': FraudEngine._analyze_location(transaction_data, profile),
            'device': FraudEngine._analyze_device(transaction_data, profile),
            'merchant': FraudEngine._analyze_merchant(transaction_data, profile),
            'velocity': FraudEngine._analyze_velocity(user_id),
            'frequency': FraudEngine._analyze_frequency(user_id),
            'time': FraudEngine._analyze_time(transaction_data),
            'country': FraudEngine._analyze_country(transaction_data, profile),
            'ip': FraudEngine._analyze_ip(transaction_data, profile),
            'behavior': FraudEngine._analyze_behavior(transaction_data, profile)
        }

        # Calculate weighted overall score
        overall_score = sum(
            scores[dim] * FraudEngine.WEIGHTS[dim]
            for dim in scores
        )

        # Apply adaptive learning adjustment
        if profile and profile.risk_tolerance > 1.0:
            overall_score = overall_score / profile.risk_tolerance

        overall_score = min(100, max(0, overall_score))

        # Generate risk factors (explainable AI)
        risk_factors = FraudEngine._generate_risk_factors(scores, transaction_data, profile)

        # Determine action based on risk score
        action = FraudEngine._determine_action(overall_score)

        # Determine risk level
        if overall_score <= 30:
            risk_level = 'low'
        elif overall_score <= 60:
            risk_level = 'medium'
        elif overall_score <= 80:
            risk_level = 'high'
        else:
            risk_level = 'critical'

        return {
            'overall_score': round(overall_score, 2),
            'individual_scores': {k: round(v, 2) for k, v in scores.items()},
            'risk_factors': risk_factors,
            'risk_level': risk_level,
            'action': action,
            'contribution_percentages': FraudEngine._calculate_contributions(scores)
        }

    @staticmethod
    def _analyze_amount(txn_data, profile):
        """Detect amount anomalies compared to user's spending profile."""
        amount = txn_data.get('amount', 0)
        if not profile or profile.total_transactions < 3:
            if amount > 1000:
                return 50
            return 10

        avg = profile.avg_transaction_amount
        std = profile.std_deviation_amount or avg * 0.3
        max_amt = profile.max_transaction_amount

        if std == 0:
            std = avg * 0.3

        # Z-score based anomaly detection
        z_score = abs(amount - avg) / std if std > 0 else 0

        score = 0
        if z_score > 4:
            score = 95
        elif z_score > 3:
            score = 80
        elif z_score > 2:
            score = 60
        elif z_score > 1.5:
            score = 40
        elif z_score > 1:
            score = 20
        else:
            score = 5

        # Bonus penalty for exceeding historical max
        if amount > max_amt * 1.5:
            score = min(100, score + 20)

        return score

    @staticmethod
    def _analyze_location(txn_data, profile):
        """Detect location anomalies."""
        country = txn_data.get('country', '')
        city = txn_data.get('city', '')

        if not profile or profile.total_transactions < 3:
            return 10

        known_countries = safe_json_loads(profile.common_countries, [])
        known_cities = safe_json_loads(profile.common_cities, [])

        score = 0
        if country and country not in known_countries:
            score += 50
        if city and city not in known_cities:
            score += 25

        # Check if location changed too quickly (impossible travel)
        last_txn = Transaction.query.filter_by(
            user_id=profile.user_id, status='approved'
        ).order_by(Transaction.created_at.desc()).first()

        if last_txn and last_txn.country and country:
            if last_txn.country != country:
                time_diff = (datetime.utcnow() - last_txn.created_at).total_seconds() / 3600
                if time_diff < 2:  # Different country within 2 hours
                    score = min(100, score + 30)

        return min(100, score)

    @staticmethod
    def _analyze_device(txn_data, profile):
        """Detect device anomalies."""
        device_type = txn_data.get('device_type', '')

        if not profile or profile.total_transactions < 3:
            return 10

        known_devices = safe_json_loads(profile.known_devices, [])

        if device_type and device_type not in known_devices:
            return 60

        return 5

    @staticmethod
    def _analyze_merchant(txn_data, profile):
        """Detect merchant anomalies."""
        merchant = txn_data.get('merchant', '')

        if not profile or profile.total_transactions < 3:
            return 10

        known_merchants = safe_json_loads(profile.favorite_merchants, {})

        if merchant and merchant not in known_merchants:
            return 40

        return 5

    @staticmethod
    def _analyze_velocity(user_id):
        """Detect velocity anomalies (too many transactions in short time)."""
        five_min_ago = datetime.utcnow() - timedelta(minutes=5)
        recent_count = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.created_at >= five_min_ago
        ).count()

        if recent_count >= 5:
            return 95
        elif recent_count >= 3:
            return 70
        elif recent_count >= 2:
            return 40
        return 5

    @staticmethod
    def _analyze_frequency(user_id):
        """Detect frequency anomalies (unusual daily pattern)."""
        today = datetime.utcnow().date()
        today_start = datetime.combine(today, datetime.min.time())
        today_count = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.created_at >= today_start
        ).count()

        profile = BehaviorProfile.query.filter_by(user_id=user_id).first()
        avg_daily = profile.avg_daily_transactions if profile else 3

        if avg_daily == 0:
            avg_daily = 3

        ratio = today_count / avg_daily if avg_daily > 0 else today_count

        if ratio > 4:
            return 90
        elif ratio > 3:
            return 70
        elif ratio > 2:
            return 45
        elif ratio > 1.5:
            return 25
        return 5

    @staticmethod
    def _analyze_time(txn_data):
        """Detect time-based anomalies."""
        hour = txn_data.get('hour', datetime.utcnow().hour)

        if hour in SUSPICIOUS_HOURS:
            return 55
        return 5

    @staticmethod
    def _analyze_country(txn_data, profile):
        """Detect country-based risk."""
        country = txn_data.get('country', '')

        # Check high-risk countries
        country_code = txn_data.get('country_code', '')
        if country_code in HIGH_RISK_COUNTRIES:
            return 75

        # Map country names to high risk
        high_risk_names = ['Nigeria', 'Russia', 'Brazil']
        if country in high_risk_names:
            return 75

        if not profile:
            return 10

        known_countries = safe_json_loads(profile.common_countries, [])
        if country and country not in known_countries:
            return 45

        return 5

    @staticmethod
    def _analyze_ip(txn_data, profile):
        """Detect IP address anomalies."""
        ip = txn_data.get('ip_address', '')

        if not profile or not ip:
            return 10

        known_ips = safe_json_loads(profile.common_ips, [])
        if ip not in known_ips:
            return 35

        return 5

    @staticmethod
    def _analyze_behavior(txn_data, profile):
        """Holistic behavioral anomaly detection."""
        if not profile or profile.total_transactions < 5:
            return 10

        anomaly_count = 0
        amount = txn_data.get('amount', 0)

        # Check if amount is far from average
        if profile.avg_transaction_amount > 0:
            if amount > profile.avg_transaction_amount * 3:
                anomaly_count += 2

        # Check payment type
        common_types = safe_json_loads(profile.common_payment_types, {})
        payment_type = txn_data.get('payment_type', '')
        if payment_type and common_types and payment_type not in common_types:
            anomaly_count += 1

        # Check time pattern
        hour = txn_data.get('hour', datetime.utcnow().hour)
        common_hours = safe_json_loads(profile.common_hours, [])
        if common_hours and hour not in common_hours:
            anomaly_count += 1

        if anomaly_count >= 4:
            return 85
        elif anomaly_count >= 3:
            return 65
        elif anomaly_count >= 2:
            return 45
        elif anomaly_count >= 1:
            return 25
        return 5

    @staticmethod
    def _generate_risk_factors(scores, txn_data, profile):
        """Generate human-readable risk factor explanations (Explainable AI)."""
        factors = []
        amount = txn_data.get('amount', 0)

        if scores['amount'] > 30:
            avg = profile.avg_transaction_amount if profile else 0
            factors.append({
                'factor': 'Amount Anomaly',
                'description': f'Transaction amount (${amount:,.2f}) is significantly higher than average (${avg:,.2f})',
                'score': scores['amount'],
                'severity': 'high' if scores['amount'] > 60 else 'medium'
            })

        if scores['location'] > 30:
            factors.append({
                'factor': 'Location Anomaly',
                'description': f'Transaction from {txn_data.get("city", "unknown")}, {txn_data.get("country", "unknown")} - not in usual locations',
                'score': scores['location'],
                'severity': 'high' if scores['location'] > 60 else 'medium'
            })

        if scores['device'] > 30:
            factors.append({
                'factor': 'New Device Detected',
                'description': f'Transaction from unrecognized {txn_data.get("device_type", "device")}',
                'score': scores['device'],
                'severity': 'medium'
            })

        if scores['merchant'] > 30:
            factors.append({
                'factor': 'Unknown Merchant',
                'description': f'{txn_data.get("merchant", "Unknown")} is not in your usual merchants',
                'score': scores['merchant'],
                'severity': 'low'
            })

        if scores['velocity'] > 30:
            factors.append({
                'factor': 'Velocity Alert',
                'description': 'Multiple transactions detected within a short time window',
                'score': scores['velocity'],
                'severity': 'high' if scores['velocity'] > 60 else 'medium'
            })

        if scores['frequency'] > 30:
            factors.append({
                'factor': 'Frequency Anomaly',
                'description': 'Unusually high number of transactions today',
                'score': scores['frequency'],
                'severity': 'medium'
            })

        if scores['time'] > 30:
            factors.append({
                'factor': 'Unusual Time',
                'description': 'Transaction initiated during unusual hours (midnight - 5 AM)',
                'score': scores['time'],
                'severity': 'medium'
            })

        if scores['country'] > 30:
            factors.append({
                'factor': 'High-Risk Country',
                'description': f'Transaction originates from a high-risk country: {txn_data.get("country", "Unknown")}',
                'score': scores['country'],
                'severity': 'high'
            })

        if scores['ip'] > 30:
            factors.append({
                'factor': 'New IP Address',
                'description': f'Transaction from unrecognized IP: {txn_data.get("ip_address", "Unknown")}',
                'score': scores['ip'],
                'severity': 'low'
            })

        if scores['behavior'] > 30:
            factors.append({
                'factor': 'Behavioral Deviation',
                'description': 'Overall transaction pattern deviates from established behavior profile',
                'score': scores['behavior'],
                'severity': 'high' if scores['behavior'] > 60 else 'medium'
            })

        # Sort by score descending
        factors.sort(key=lambda x: x['score'], reverse=True)
        return factors

    @staticmethod
    def _determine_action(risk_score):
        """Determine action based on risk score using Dynamic Risk Engine."""
        if risk_score <= 30:
            return 'approve'
        elif risk_score <= 60:
            return 'otp_verification'
        elif risk_score <= 80:
            return 'hold'
        else:
            return 'block'

    @staticmethod
    def _calculate_contributions(scores):
        """Calculate percentage contribution of each risk dimension."""
        total = sum(scores[dim] * FraudEngine.WEIGHTS[dim] for dim in scores)
        if total == 0:
            return {dim: 0 for dim in scores}

        contributions = {}
        for dim in scores:
            weighted = scores[dim] * FraudEngine.WEIGHTS[dim]
            contributions[dim] = round((weighted / total) * 100, 1) if total > 0 else 0

        return contributions

    @staticmethod
    def save_risk_score(user_id, transaction_id, analysis_result):
        """Persist risk score analysis to database."""
        scores = analysis_result['individual_scores']
        risk_record = RiskScore(
            user_id=user_id,
            transaction_id=transaction_id,
            overall_score=analysis_result['overall_score'],
            amount_score=scores.get('amount', 0),
            location_score=scores.get('location', 0),
            device_score=scores.get('device', 0),
            merchant_score=scores.get('merchant', 0),
            velocity_score=scores.get('velocity', 0),
            frequency_score=scores.get('frequency', 0),
            time_score=scores.get('time', 0),
            country_score=scores.get('country', 0),
            ip_score=scores.get('ip', 0),
            behavior_score=scores.get('behavior', 0),
            risk_level=analysis_result['risk_level'],
            action_taken=analysis_result['action']
        )
        db.session.add(risk_record)
        db.session.commit()
        return risk_record
