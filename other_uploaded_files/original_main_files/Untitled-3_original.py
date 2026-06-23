"""
Fiyat tahmin modeli eğitimi:
- arabam_temiz_genis.csv verisini okur
- Kategorik alanları LabelEncoder ile dönüştürür
- RandomForestRegressor ile modeli eğitir
- Model ve encoder'ları joblib ile kaydeder
"""

import warnings
warnings.filterwarnings("ignore")

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

DATA_PATH = "arabam_temiz_genis.csv"
MODEL_PATH = "model.pkl"
ENCODERS_PATH = "label_encoders.pkl"
FEATURES_PATH = "features.pkl"

def main():
    print("=" * 70)
    print("ARABA FİYAT TAHMİN MODELİ EĞİTİMİ")
    print("=" * 70)

    # 1) Veri yükleme
    print("\n📂 Veri yükleniyor...")
    df = pd.read_csv(DATA_PATH)
    print(f"✅ Veri yüklendi: {df.shape[0]} satır, {df.shape[1]} sütun")

    # 2) Özellik seçimi (Satici_Turu veri setinde yoksa otomatik düşer)
    base_features = ["Model", "Yil", "KM", "Renk", "Satici_Turu"]
    target = "Fiyat"

    available_features = [c for c in base_features if c in df.columns]
    missing = [c for c in base_features if c not in df.columns]
    if missing:
        print(f"ℹ️ Eksik sütunlar bulundu ve atlandı: {missing}")
    if target not in df.columns:
        raise ValueError(f"'{target}' sütunu zorunlu ve veri setinde yok.")

    features = available_features
    if not features:
        raise ValueError("Hiç özellik kalmadı; en az bir özellik gerekir.")

    # 3) Boş değer temizleme
    if df[features + [target]].isnull().any().any():
        print("⚠️ Boş değerler temizleniyor...")
        df = df.dropna(subset=features + [target])

    # 4) Kategorik verileri encode etme
    print("\n🔤 Kategorik veriler dönüştürülüyor...")
    label_encoders = {}
    for col in features:
        if df[col].dtype == "object":
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))
            label_encoders[col] = le
            print(f"  ✅ {col}: {len(le.classes_)} sınıf")

    # 5) Veri ayırma
    X = df[features]
    y = df[target]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    print(f"\n📊 Eğitim verisi: {X_train.shape[0]} | Test verisi: {X_test.shape[0]}")

    # 6) Model eğitimi
    print("\n🤖 Model eğitiliyor...")
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=1,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    print("✅ Model eğitildi")

    # 7) Değerlendirme
    y_pred_train = model.predict(X_train)
    y_pred_test = model.predict(X_test)
    train_r2 = r2_score(y_train, y_pred_train)
    test_r2 = r2_score(y_test, y_pred_test)
    mae = mean_absolute_error(y_test, y_pred_test)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred_test))

    print("\n📈 Performans:")
    print(f"  Eğitim R²: {train_r2:.4f}")
    print(f"  Test R² : {test_r2:.4f}")
    print(f"  Test MAE: {mae:.2f} TL")
    print(f"  Test RMSE: {rmse:.2f} TL")

    # 8) Özellik önemi
    print("\n⭐ Özellik önemleri:")
    for name, score in sorted(
        zip(features, model.feature_importances_), key=lambda x: x[1], reverse=True
    ):
        print(f"  {name}: {score:.4f}")

    # 9) Kaydetme
    print("\n💾 Model dosyaları kaydediliyor...")
    joblib.dump(model, MODEL_PATH)
    joblib.dump(label_encoders, ENCODERS_PATH)
    joblib.dump(features, FEATURES_PATH)
    print("✅ Kayıt tamamlandı:")
    print(f"   - {MODEL_PATH}")
    print(f"   - {ENCODERS_PATH}")
    print(f"   - {FEATURES_PATH}")

    print("\n✨ Eğitim tamamlandı. Artık 'streamlit run app.py' çalıştırabilirsiniz.")

if __name__ == "__main__":
    main()