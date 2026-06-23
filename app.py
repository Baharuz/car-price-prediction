"""
Streamlit interface for the car price prediction model.

Run:
    streamlit run app.py
"""

from pathlib import Path
import json

import joblib
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODELS_DIR / "car_price_model.pkl"
ENCODERS_PATH = MODELS_DIR / "label_encoders.pkl"
FEATURES_PATH = MODELS_DIR / "features.pkl"
METRICS_PATH = MODELS_DIR / "metrics.json"


@st.cache_resource
def load_artifacts():
    model = joblib.load(MODEL_PATH)
    encoders = joblib.load(ENCODERS_PATH)
    features = joblib.load(FEATURES_PATH)
    metrics = {}
    if METRICS_PATH.exists():
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return model, encoders, features, metrics


def safe_encode(encoder, value):
    value = str(value)
    if value in encoder.classes_:
        return int(encoder.transform([value])[0])
    return int(encoder.transform([encoder.classes_[0]])[0])


def main():
    st.set_page_config(page_title="Car Price Prediction", page_icon="🚗", layout="centered")
    st.title("🚗 Used Car Price Prediction")
    st.write("Enter car features and estimate the used car price.")

    if not MODEL_PATH.exists():
        st.warning("Model files are not found. First run `python src/model/train_model.py`.")
        return

    model, encoders, features, metrics = load_artifacts()

    user_input = {}
    with st.form("prediction_form"):
        for feature in features:
            if feature in encoders:
                options = list(encoders[feature].classes_)
                user_input[feature] = st.selectbox(feature, options)
            else:
                default_value = 0
                if feature == "Yil":
                    default_value = 2018
                elif feature == "KM":
                    default_value = 80000
                user_input[feature] = st.number_input(feature, value=float(default_value), step=1.0)

        submitted = st.form_submit_button("Predict Price")

    if submitted:
        row = {}
        for feature in features:
            value = user_input.get(feature, "Bilinmiyor")
            if feature in encoders:
                row[feature] = safe_encode(encoders[feature], value)
            else:
                row[feature] = pd.to_numeric(value, errors="coerce")

        input_df = pd.DataFrame([row], columns=features).fillna(0)
        prediction = model.predict(input_df)[0]
        st.success(f"Estimated price: {prediction:,.0f} TL")

    if metrics:
        with st.expander("Model metrics"):
            st.json(metrics)


if __name__ == "__main__":
    main()
