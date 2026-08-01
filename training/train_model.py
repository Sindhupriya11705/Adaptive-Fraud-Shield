"""
Standalone script to train the LSTM fraud detection model.
Usage: python training/train_model.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.ml_model import FraudMLModel


def main():
    print("=" * 50)
    print("  LSTM Fraud Detection Model Training")
    print("=" * 50)

    model = FraudMLModel(
        model_path='models/fraud_model.h5',
        scaler_path='models/scaler.pkl'
    )

    print("\n[1/3] Generating synthetic training data...")
    df, labels = model.generate_training_data(num_samples=10000)
    print(f"  Generated {len(df)} samples ({sum(labels)} fraud, {len(labels)-sum(labels)} legitimate)")
    print(f"  Fraud ratio: {sum(labels)/len(labels)*100:.1f}%")

    print("\n[2/3] Training LSTM model...")
    result = model.train(df, labels)

    if result['status'] == 'success':
        print(f"\n[3/3] Training complete!")
        print(f"  Accuracy:      {result['accuracy']*100:.2f}%")
        print(f"  Val Accuracy:  {result['val_accuracy']*100:.2f}%")
        print(f"  AUC Score:     {result['auc_score']*100:.2f}%")
        print(f"  Epochs:        {result['epochs_trained']}")
        print(f"\n  Model saved to: models/fraud_model.h5")
        print(f"  Scaler saved to: models/scaler.pkl")
    else:
        print(f"\n  Error: {result.get('message', 'Unknown error')}")
        print("  Note: TensorFlow is required for model training.")
        print("  The system will use rule-based scoring as fallback.")

    print("\n" + "=" * 50)


if __name__ == '__main__':
    main()
