"""Behavioral profiling service - learns and updates user spending patterns."""
import json
from datetime import datetime, timedelta
from collections import Counter
from extensions import db
from models.behavior_profile import BehaviorProfile
from models.transaction import Transaction
from utils.helpers import safe_json_loads
import numpy as np


class BehaviorService:
    """Manages user behavioral profiles with adaptive learning."""

    @staticmethod
    def get_or_create_profile(user_id):
        """Get existing profile or create a new one."""
        profile = BehaviorProfile.query.filter_by(user_id=user_id).first()
        if not profile:
            profile = BehaviorProfile(user_id=user_id)
            db.session.add(profile)
            db.session.commit()
        return profile

    @staticmethod
    def update_profile(user_id):
        """Recalculate behavioral profile from transaction history."""
        profile = BehaviorService.get_or_create_profile(user_id)
        transactions = Transaction.query.filter_by(
            user_id=user_id, status='approved'
        ).order_by(Transaction.created_at.desc()).all()

        if not transactions:
            return profile

        amounts = [t.amount for t in transactions]
        profile.avg_transaction_amount = float(np.mean(amounts))
        profile.max_transaction_amount = float(np.max(amounts))
        profile.min_transaction_amount = float(np.min(amounts))
        profile.std_deviation_amount = float(np.std(amounts)) if len(amounts) > 1 else 0.0
        profile.total_transactions = len(transactions)
        profile.total_spent = float(np.sum(amounts))

        # Merchant patterns
        merchant_counts = Counter(t.merchant for t in transactions if t.merchant)
        profile.favorite_merchants = json.dumps(dict(merchant_counts.most_common(10)))

        category_counts = Counter(t.merchant_category for t in transactions if t.merchant_category)
        profile.merchant_categories = json.dumps(dict(category_counts.most_common(10)))

        # Time patterns
        hours = [t.created_at.hour for t in transactions if t.created_at]
        if hours:
            profile.avg_transaction_hour = float(np.mean(hours))
            hour_counts = Counter(hours)
            profile.common_hours = json.dumps(
                [h for h, _ in hour_counts.most_common(5)]
            )

        days = [t.created_at.strftime('%A') for t in transactions if t.created_at]
        if days:
            day_counts = Counter(days)
            profile.common_days = json.dumps(
                [d for d, _ in day_counts.most_common(5)]
            )

        # Location patterns
        countries = [t.country for t in transactions if t.country]
        if countries:
            profile.common_countries = json.dumps(
                list(set(Counter(countries).most_common(5).__iter__().__next__()[0]
                         for _ in range(1)))
            )
            country_list = [c for c, _ in Counter(countries).most_common(5)]
            profile.common_countries = json.dumps(country_list)

        cities = [t.city for t in transactions if t.city]
        if cities:
            city_list = [c for c, _ in Counter(cities).most_common(10)]
            profile.common_cities = json.dumps(city_list)

        ips = [t.ip_address for t in transactions if t.ip_address]
        if ips:
            ip_list = [i for i, _ in Counter(ips).most_common(10)]
            profile.common_ips = json.dumps(ip_list)

        # Device patterns
        devices = [t.device_type for t in transactions if t.device_type]
        if devices:
            device_list = list(set(devices))
            profile.known_devices = json.dumps(device_list)
            device_counts = Counter(devices)
            profile.primary_device = device_counts.most_common(1)[0][0]

        # Payment type patterns
        payment_types = Counter(t.payment_type for t in transactions if t.payment_type)
        profile.common_payment_types = json.dumps(dict(payment_types))

        # Velocity (daily averages over last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent = [t for t in transactions if t.created_at and t.created_at >= thirty_days_ago]
        if recent:
            daily_counts = Counter(t.created_at.date() for t in recent)
            profile.avg_daily_transactions = float(np.mean(list(daily_counts.values())))
            profile.max_daily_transactions = max(daily_counts.values())
            daily_amounts = {}
            for t in recent:
                day = t.created_at.date()
                daily_amounts[day] = daily_amounts.get(day, 0) + t.amount
            profile.avg_daily_amount = float(np.mean(list(daily_amounts.values())))

        profile.last_transaction_at = transactions[0].created_at if transactions else None
        profile.profile_updated_at = datetime.utcnow()

        db.session.commit()
        return profile

    @staticmethod
    def update_after_transaction(user_id, transaction):
        """Incrementally update profile after a new transaction."""
        profile = BehaviorService.get_or_create_profile(user_id)

        # Update running averages
        n = profile.total_transactions
        old_avg = profile.avg_transaction_amount

        profile.total_transactions = n + 1
        profile.total_spent += transaction.amount
        profile.avg_transaction_amount = (old_avg * n + transaction.amount) / (n + 1)

        if transaction.amount > profile.max_transaction_amount:
            profile.max_transaction_amount = transaction.amount

        if profile.min_transaction_amount == 0 or transaction.amount < profile.min_transaction_amount:
            profile.min_transaction_amount = transaction.amount

        # Update merchants
        merchants = safe_json_loads(profile.favorite_merchants, {})
        merchants[transaction.merchant] = merchants.get(transaction.merchant, 0) + 1
        profile.favorite_merchants = json.dumps(merchants)

        # Update categories
        categories = safe_json_loads(profile.merchant_categories, {})
        if transaction.merchant_category:
            categories[transaction.merchant_category] = categories.get(transaction.merchant_category, 0) + 1
            profile.merchant_categories = json.dumps(categories)

        # Update locations
        if transaction.country:
            countries = safe_json_loads(profile.common_countries, [])
            if transaction.country not in countries:
                countries.append(transaction.country)
            profile.common_countries = json.dumps(countries)

        if transaction.city:
            cities = safe_json_loads(profile.common_cities, [])
            if transaction.city not in cities:
                cities.append(transaction.city)
            profile.common_cities = json.dumps(cities)

        # Update devices
        if transaction.device_type:
            devices = safe_json_loads(profile.known_devices, [])
            if transaction.device_type not in devices:
                devices.append(transaction.device_type)
            profile.known_devices = json.dumps(devices)

        profile.last_transaction_at = datetime.utcnow()
        profile.profile_updated_at = datetime.utcnow()

        db.session.commit()
        return profile

    @staticmethod
    def adapt_from_approval(user_id):
        """Reduce future risk when user approves a suspicious transaction (adaptive learning)."""
        profile = BehaviorService.get_or_create_profile(user_id)
        profile.approved_suspicious_count += 1
        # Increase risk tolerance (reduces future risk scores slightly)
        profile.risk_tolerance = min(1.5, profile.risk_tolerance + 0.05)
        profile.profile_updated_at = datetime.utcnow()
        db.session.commit()
        return profile

    @staticmethod
    def mark_false_positive(user_id):
        """Track false positives for adaptive learning."""
        profile = BehaviorService.get_or_create_profile(user_id)
        profile.false_positive_count += 1
        profile.risk_tolerance = min(1.5, profile.risk_tolerance + 0.03)
        db.session.commit()
        return profile

    @staticmethod
    def get_spending_timeline(user_id, days=30):
        """Get daily spending data for timeline charts."""
        start_date = datetime.utcnow() - timedelta(days=days)
        transactions = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.status == 'approved',
            Transaction.created_at >= start_date
        ).order_by(Transaction.created_at).all()

        daily_data = {}
        for t in transactions:
            day = t.created_at.strftime('%Y-%m-%d')
            if day not in daily_data:
                daily_data[day] = {'total': 0, 'count': 0, 'merchants': {}}
            daily_data[day]['total'] += t.amount
            daily_data[day]['count'] += 1
            if t.merchant:
                daily_data[day]['merchants'][t.merchant] = \
                    daily_data[day]['merchants'].get(t.merchant, 0) + 1

        return daily_data
