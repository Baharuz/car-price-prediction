"""
Train a machine learning model for used car price prediction.

Input : data/processed/arabam_temiz_genis.csv
Output: models/car_price_model.pkl, models/label_encoders.pkl, models/features.pkl, models/metrics.json
"""

from pathlib import Path
import json
import warnings

warnings.filterwarnings("ignore")

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "arabam_temiz_genis.csv"
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODELS_DIR / "car_price_model.pkl"
ENCODERS_PATH = MODELS_DIR / "label_encoders.pkl"
FEATURES_PATH = MODELS_DIR / "features.pkl"
METRICS_PATH = MODELS_DIR / "metrics.json"

BASE_FEATURES = [
    "Marka", "Seri", "Model", "Model_Versiyon", "Yil", "KM", "Renk",
    "Motor_CC", "Motor_HP", "Vites", "Yakit", "Kabin", "Cekis",
    "Durumu", "Garanti", "Takas", "Plaka_Uyruk",
]
TARGET = "Fiyat"


def train_model(data_path: Path = DATA_PATH):
    if not data_path.exists():
        raise FileNotFoundError(
            f"Processed data file not found: {data_path}. Run src/data_processing/clean_car_data.py first."
        )

    print("=" * 70)
    print("CAR PRICE PREDICTION MODEL TRAINING")
    print("=" * 70)

    df = pd.read_csv(data_path)
    print(f"Data loaded: {df.shape[0]} rows, {df.shape[1]} columns")

    if TARGET not in df.columns:
        raise ValueError(f"Required target column not found: {TARGET}")

    available_features = [col for col in BASE_FEATURES if col in df.columns]
    missing_features = [col for col in BASE_FEATURES if col not in df.columns]
    if missing_features:
        print(f"Skipped missing columns: {missing_features}")

    if not available_features:
        raise ValueError("No usable feature columns found.")

    df = df[available_features + [TARGET]].copy()
    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    df = df.dropna(subset=[TARGET])

    # Fill numeric and categorical values before encoding
    label_encoders = {}
    feature_types = {}
    for col in available_features:
        if df[col].dtype == "object":
            df[col] = df[col].fillna("Bilinmiyor").astype(str)
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col])
            label_encoders[col] = le
            feature_types[col] = "categorical"
            print(f"Encoded {col}: {len(le.classes_)} classes")
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            median_value = df[col].median()
            df[col] = df[col].fillna(median_value)
            feature_types[col] = "numeric"

    X = df[available_features]
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = RandomForestRegressor(
        n_estimators=250,
        random_state=42,
        n_jobs=-1,
        min_samples_split=2,
        min_samples_leaf=1,
    )
    model.fit(X_train, y_train)

    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)

    metrics = {
        "train_r2": float(r2_score(y_train, y_train_pred)),
        "test_r2": float(r2_score(y_test, y_test_pred)),
        "test_mae": float(mean_absolute_error(y_test, y_test_pred)),
        "test_rmse": float(np.sqrt(mean_squared_error(y_test, y_test_pred))),
        "train_rows": int(X_train.shape[0]),
        "test_rows": int(X_test.shape[0]),
        "features": available_features,
        "feature_types": feature_types,
    }

    print("\nModel performance:")
    print(f"Train R² : {metrics['train_r2']:.4f}")
    print(f"Test R²  : {metrics['test_r2']:.4f}")
    print(f"Test MAE : {metrics['test_mae']:.2f} TL")
    print(f"Test RMSE: {metrics['test_rmse']:.2f} TL")

    print("\nFeature importance:")
    for name, score in sorted(
        zip(available_features, model.feature_importances_), key=lambda item: item[1], reverse=True
    ):
        print(f"{name:20s}: {score:.4f}")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(label_encoders, ENCODERS_PATH)
    joblib.dump(available_features, FEATURES_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\nSaved files:")
    print(f"- {MODEL_PATH}")
    print(f"- {ENCODERS_PATH}")
    print(f"- {FEATURES_PATH}")
    print(f"- {METRICS_PATH}")
    print("=" * 70)

    return model, metrics


def main():
    train_model()


if __name__ == "__main__":
    main()
