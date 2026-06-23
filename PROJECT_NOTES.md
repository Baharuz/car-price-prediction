# Proje Notları

Bu klasör GitHub'a doğrudan yüklenebilir şekilde düzenlendi.

Ana proje: `Car Price Prediction`

Ana dosyalar:

- `src/data_collection/arabam_scraper.py`: arabam.com ilan verilerini çeker.
- `src/data_processing/clean_car_data.py`: ham veriyi temizler.
- `src/model/train_model.py`: RandomForestRegressor modeli eğitir.
- `src/model/predict.py`: eğitilmiş modelle tahmin yapar.
- `app.py`: Streamlit arayüzü.
- `notebooks/01_eda_model_training.ipynb`: notebook çalışması.

GitHub'a atmak için:

```bash
git init
git add .
git commit -m "Add car price prediction project"
git branch -M main
git remote add origin https://github.com/Baharuz/car-price-prediction.git
git push -u origin main
```

Not: `other_uploaded_files/` klasörüne gönderdiğin diğer dosyalar da eklendi. Ana proje karışmasın diye ayrı tutuldu.
