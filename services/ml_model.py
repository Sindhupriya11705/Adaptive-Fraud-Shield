"""
LSTM Deep Learning model for fraud probability prediction.
Uses TensorFlow/Keras with scikit-learn preprocessing.
"""
import os
import json
import numpy as np
import pandas as pd
import joblib
from datetime import datetime
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score

# Suppress TF warnings for cleaner output
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential, load_model
    from tensorflow.keras.layers import LSTM, Dense, Dropout, BatchNormalization
    from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
    from tensorflow.keras.optimizers import Adam
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False


class FraudMLModel:
    """LSTM-based fraud detection model with training and prediction capabilities."""

    def __init__(self, model_path='models/fraud_model.h5', scaler_path='models/scaler.pkl'):
        self.model_path = model_path
        self.scaler_path = scaler_path
        self.model = None
        self.scaler = None
        self.label_encoders = {}
        self.feature_columns = [
            'amount', 'hour', 'day_of_week', 'merchant_encoded',
            'country_encoded', 'device_encoded', 'payment_encoded',
            'amount_zscore', 'velocity_count', 'is_new_device',
            'is_new_country', 'is_suspicious_hour', 'amount_ratio'
        ]
        self._load_model()

    def _load_model(self):
        """Load pre-trained model and scaler if available."""
        if not TF_AVAILABLE:
            return

        try:
            if os.path.exists(self.model_path):
                self.model = load_model(self.model_path)
            if os.path.exists(self.scaler_path):
                self.scaler = joblib.load(self.scaler_path)
        except Exception:
            self.model = None
            self.scaler = None

    def _build_model(self, input_shape):
        """Build LSTM architecture."""
        if not TF_AVAILABLE:
            return None

        model = Sequential([
            LSTM(128, input_shape=input_shape, return_sequences=True),
            BatchNormalization(),
            Dropout(0.3),
            LSTM(64, return_sequences=False),
            BatchNormalization(),
            Dropout(0.3),
            Dense(32, activation='relu'),
            Dropout(0.2),
            Dense(16, activation='relu'),
            Dense(1, activation='sigmoid')
        ])

        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy']
        )

        return model

    def prepare_features(self, transaction_data, profile_data=None):
        """Extract and encode features from transaction data."""
        features = {}

        features['amount'] = float(transaction_data.get('amount', 0))
        features['hour'] = int(transaction_data.get('hour', datetime.utcnow().hour))
        features['day_of_week'] = datetime.utcnow().weekday()

        # Encode categorical features
        merchant = transaction_data.get('merchant', 'Unknown')
        features['merchant_encoded'] = hash(merchant) % 100

        country = transaction_data.get('country', 'Unknown')
        features['country_encoded'] = hash(country) % 50

        device = transaction_data.get('device_type', 'Unknown')
        features['device_encoded'] = hash(device) % 10

        payment = transaction_data.get('payment_type', 'card')
        features['payment_encoded'] = hash(payment) % 10

        # Derived features
        avg_amount = profile_data.get('avg_amount', 100) if profile_data else 100
        std_amount = profile_data.get('std_amount', 50) if profile_data else 50

        if std_amount == 0:
            std_amount = avg_amount * 0.3

        features['amount_zscore'] = (features['amount'] - avg_amount) / std_amount if std_amount > 0 else 0
        features['velocity_count'] = int(transaction_data.get('velocity_count', 0))
        features['is_new_device'] = 1 if transaction_data.get('is_new_device', False) else 0
        features['is_new_country'] = 1 if transaction_data.get('is_new_country', False) else 0
        features['is_suspicious_hour'] = 1 if features['hour'] in range(0, 5) else 0
        features['amount_ratio'] = features['amount'] / avg_amount if avg_amount > 0 else 1

        return [features.get(col, 0) for col in self.feature_columns]

    def predict(self, transaction_data, profile_data=None):
        """
        Predict fraud probability for a transaction.
        Returns probability between 0 and 1.
        """
        features = self.prepare_features(transaction_data, profile_data)
        feature_array = np.array(features).reshape(1, -1)

        if self.model and self.scaler and TF_AVAILABLE:
            try:
                scaled = self.scaler.transform(feature_array)
                # Reshape for LSTM: (samples, timesteps, features)
                lstm_input = scaled.reshape(1, 1, len(self.feature_columns))
                prediction = float(self.model.predict(lstm_input, verbose=0)[0][0])
                return prediction
            except Exception:
                pass

        # Fallback: rule-based scoring when model isn't trained
        return self._rule_based_predict(features)

    def _rule_based_predict(self, features):
        """Fallback rule-based prediction when ML model isn't available."""
        score = 0.1  # base probability

        # Amount z-score contribution
        zscore = abs(features[7])  # amount_zscore
        if zscore > 3:
            score += 0.35
        elif zscore > 2:
            score += 0.20
        elif zscore > 1:
            score += 0.10

        # Velocity
        velocity = features[8]  # velocity_count
        if velocity > 4:
            score += 0.25
        elif velocity > 2:
            score += 0.15

        # New device
        if features[9]:  # is_new_device
            score += 0.10

        # New country
        if features[10]:  # is_new_country
            score += 0.15

        # Suspicious hour
        if features[11]:  # is_suspicious_hour
            score += 0.10

        # Amount ratio
        ratio = features[12]  # amount_ratio
        if ratio > 5:
            score += 0.20
        elif ratio > 3:
            score += 0.10

        return min(0.99, max(0.01, score))

    def train(self, transactions_df, labels):
        """Train LSTM model on transaction data."""
        if not TF_AVAILABLE:
            return {'status': 'error', 'message': 'TensorFlow not available'}

        # Prepare features
        X = transactions_df[self.feature_columns].values
        y = np.array(labels)

        # Scale features
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42, stratify=y
        )

        # Reshape for LSTM
        X_train = X_train.reshape(X_train.shape[0], 1, X_train.shape[1])
        X_test = X_test.reshape(X_test.shape[0], 1, X_test.shape[1])

        # Build and train model
        self.model = self._build_model((1, len(self.feature_columns)))

        callbacks = [
            EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True),
            ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=3)
        ]

        history = self.model.fit(
            X_train, y_train,
            epochs=50,
            batch_size=32,
            validation_data=(X_test, y_test),
            callbacks=callbacks,
            verbose=0
        )

        # Evaluate
        y_pred = (self.model.predict(X_test, verbose=0) > 0.5).astype(int)
        y_pred_proba = self.model.predict(X_test, verbose=0)

        # Save model and scaler
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        self.model.save(self.model_path)
        joblib.dump(self.scaler, self.scaler_path)

        auc = roc_auc_score(y_test, y_pred_proba)

        return {
            'status': 'success',
            'accuracy': float(history.history['accuracy'][-1]),
            'val_accuracy': float(history.history['val_accuracy'][-1]),
            'auc_score': float(auc),
            'epochs_trained': len(history.history['loss']),
            'train_samples': len(X_train),
            'test_samples': len(X_test)
        }

    def generate_training_data(self, num_samples=5000):
        """Generate synthetic training data for model training."""
        np.random.seed(42)
        data = []
        labels = []

        for i in range(num_samples):
            is_fraud = np.random.random() < 0.15  # 15% fraud rate

            if is_fraud:
                amount = np.random.exponential(2000) + 500
                hour = np.random.choice([0, 1, 2, 3, 4, 23])
                velocity = np.random.randint(3, 8)
                new_device = np.random.choice([0, 1], p=[0.2, 0.8])
                new_country = np.random.choice([0, 1], p=[0.3, 0.7])
                amount_zscore = np.random.uniform(2, 6)
                amount_ratio = np.random.uniform(3, 10)
            else:
                amount = np.random.exponential(100) + 10
                hour = np.random.choice(range(8, 23))
                velocity = np.random.randint(0, 3)
                new_device = np.random.choice([0, 1], p=[0.9, 0.1])
                new_country = np.random.choice([0, 1], p=[0.95, 0.05])
                amount_zscore = np.random.uniform(-1, 1.5)
                amount_ratio = np.random.uniform(0.5, 2)

            record = {
                'amount': round(amount, 2),
                'hour': hour,
                'day_of_week': np.random.randint(0, 7),
                'merchant_encoded': np.random.randint(0, 100),
                'country_encoded': np.random.randint(0, 50),
                'device_encoded': np.random.randint(0, 10),
                'payment_encoded': np.random.randint(0, 5),
                'amount_zscore': round(amount_zscore, 2),
                'velocity_count': velocity,
                'is_new_device': new_device,
                'is_new_country': new_country,
                'is_suspicious_hour': 1 if hour in range(0, 5) else 0,
                'amount_ratio': round(amount_ratio, 2)
            }
            data.append(record)
            labels.append(1 if is_fraud else 0)

        df = pd.DataFrame(data)
        return df, labels


# Global model instance
fraud_ml_model = FraudMLModel()
