"""
Prediction helper for the trained car price model.
"""

from pathlib import Path
from typing import Dict, Any

import joblib
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODELS_DIR / "car_price_model.pkl"
ENCODERS_PATH = MODELS_DIR / "label_encoders.pkl"
FEATURES_PATH = MODELS_DIR / "features.pkl"


def _safe_label_encode(encoder, value):
    value = str(value)
    if value in encoder.classes_:
        return int(encoder.transform([value])[0])
    # Unseen class fallback: use the first known class instead of crashing.
    return int(encoder.transform([encoder.classes_[0]])[0])


def load_artifacts():
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Model file not found. Run src/model/train_model.py first.")
    model = joblib.load(MODEL_PATH)
    encoders = joblib.load(ENCODERS_PATH)
    features = joblib.load(FEATURES_PATH)
    return model, encoders, features


def predict_price(car_features: Dict[str, Any]) -> float:
    model, encoders, features = load_artifacts()

    row = {}
    for feature in features:
        value = car_features.get(feature, "Bilinmiyor")
        if feature in encoders:
            row[feature] = _safe_label_encode(encoders[feature], value)
        else:
            row[feature] = pd.to_numeric(value, errors="coerce")

    df = pd.DataFrame([row], columns=features).fillna(0)
    prediction = model.predict(df)[0]
    return float(prediction)


if __name__ == "__main__":
    sample_car = {
        "Marka": "Volkswagen",
        "Seri": "Golf",
        "Model": "Golf",
        "Yil": 2018,
        "KM": 85000,
        "Renk": "Beyaz",
        "Vites": "Otomatik",
        "Yakit": "Benzin",
    }
    print(f"Predicted price: {predict_price(sample_car):,.0f} TL")
