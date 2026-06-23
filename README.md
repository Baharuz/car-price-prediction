# Car Price Prediction

Used car price prediction project using web scraping, data cleaning, exploratory data analysis and machine learning.

## Project Overview

This project collects used car listing data from arabam.com and trains a machine learning model to estimate used car prices.

The workflow includes:

- Web scraping with Selenium
- Raw data collection
- Data cleaning and preprocessing
- Exploratory data analysis with Jupyter Notebook
- Random Forest regression model training
- Model evaluation
- Optional Streamlit prediction interface

## Technologies

- Python
- Pandas
- NumPy
- Scikit-learn
- Selenium
- Undetected ChromeDriver
- Joblib
- Jupyter Notebook
- Streamlit

## Project Structure

```text
car-price-prediction/
├── app.py
├── notebooks/
│   └── 01_eda_model_training.ipynb
├── src/
│   ├── data_collection/
│   │   └── arabam_scraper.py
│   ├── data_processing/
│   │   └── clean_car_data.py
│   └── model/
│       ├── train_model.py
│       └── predict.py
├── data/
│   ├── raw/
│   └── processed/
├── models/
├── other_uploaded_files/
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

```bash
git clone https://github.com/Baharuz/car-price-prediction.git
cd car-price-prediction
pip install -r requirements.txt
```

## Usage

### 1. Collect data

```bash
python src/data_collection/arabam_scraper.py
```

This creates:

```text
data/raw/arabam_raw_genis.csv
data/processed/arabam_temiz_genis.csv
```

### 2. Clean data manually

```bash
python src/data_processing/clean_car_data.py
```

### 3. Train model

```bash
python src/model/train_model.py
```

This creates model artifacts inside the `models/` folder.

### 4. Run the prediction interface

```bash
streamlit run app.py
```

## Model

The project uses `RandomForestRegressor` for used car price prediction.

Evaluation metrics:

- MAE
- RMSE
- R² score

## Notes

- Data files and trained model files are ignored by Git to keep the repository clean.
- Empty `data/` and `models/` folders are kept with `.gitkeep` files.
- Extra files uploaded with the project are placed under `other_uploaded_files/` so the main repository structure stays clean.

## Purpose

This project was developed for educational and portfolio purposes.
