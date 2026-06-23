"""
Data cleaning script for the car price prediction project.

Input : data/raw/arabam_raw_genis.csv
Output: data/processed/arabam_temiz_genis.csv
"""

from pathlib import Path
import re

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "arabam_raw_genis.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "arabam_temiz_genis.csv"


def _clean_price(value):
    if pd.isna(value) or str(value).strip().upper() in {"", "N/A", "NONE", "NAN"}:
        return np.nan
    clean_text = re.sub(r"[^0-9]", "", str(value))
    if not clean_text:
        return np.nan
    return float(clean_text)


def _clean_km(value):
    if pd.isna(value) or str(value).strip().upper() in {"", "N/A", "NONE", "NAN"}:
        return np.nan
    clean_text = re.sub(r"[^0-9]", "", str(value))
    if not clean_text:
        return np.nan
    return int(clean_text)


def _clean_year(value):
    if pd.isna(value) or str(value).strip().upper() in {"", "N/A", "NONE", "NAN"}:
        return np.nan
    clean_text = re.sub(r"[^0-9]", "", str(value))
    if not clean_text:
        return np.nan
    year = int(clean_text[:4])
    if 1980 <= year <= 2026:
        return year
    return np.nan


def _extract_number(value):
    if pd.isna(value) or str(value).strip().upper() in {"", "N/A", "NONE", "NAN"}:
        return np.nan
    match = re.search(r"(\d{2,4})", str(value))
    if not match:
        return np.nan
    return int(match.group(1))


def clean_car_data(input_file: Path = INPUT_FILE, output_file: Path = OUTPUT_FILE) -> pd.DataFrame:
    if not input_file.exists():
        raise FileNotFoundError(
            f"Raw data file not found: {input_file}. Run src/data_collection/arabam_scraper.py first."
        )

    df = pd.read_csv(input_file)
    original_rows, original_cols = df.shape

    print("=" * 70)
    print("CAR DATA CLEANING STARTED")
    print("=" * 70)
    print(f"Input: {original_rows} rows, {original_cols} columns")

    # Standardize missing markers
    df = df.replace(["N/A", "n/a", "None", "none", "", "-"], np.nan)

    # Create numeric columns from scraped text fields
    if "Fiyat" in df.columns:
        df["Fiyat"] = df["Fiyat"].apply(_clean_price)
    if "KM" in df.columns:
        df["KM"] = df["KM"].apply(_clean_km)
    if "Yil" in df.columns:
        df["Yil"] = df["Yil"].apply(_clean_year)
    if "Motor" in df.columns and "Motor_CC" not in df.columns:
        df["Motor_CC"] = df["Motor"].apply(_extract_number)
    if "Motor_Gucu" in df.columns and "Motor_HP" not in df.columns:
        df["Motor_HP"] = df["Motor_Gucu"].apply(_extract_number)

    # Required fields for model training
    required = [col for col in ["Fiyat", "Model", "Yil", "KM"] if col in df.columns]
    if required:
        df = df.dropna(subset=required)

    if "Fiyat" in df.columns:
        df = df[(df["Fiyat"] > 0) & (df["Fiyat"] < 20_000_000)]

    # Fill categorical features
    categorical_cols = [
        "Marka", "Seri", "Model", "Model_Versiyon", "Renk", "Vites", "Yakit",
        "Kabin", "Cekis", "Durumu", "Garanti", "Takas", "Plaka_Uyruk",
    ]
    for col in categorical_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).fillna("Bilinmiyor")
            df[col] = df[col].replace({"nan": "Bilinmiyor", "None": "Bilinmiyor"})

    # Fill numeric features with median
    numeric_cols = ["Yil", "KM", "Motor_CC", "Motor_HP"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            median_value = df[col].median()
            if pd.notna(median_value):
                df[col] = df[col].fillna(median_value)

    # Remove columns that are mostly empty after cleaning
    missing_pct = df.isna().mean() * 100
    cols_to_drop = [col for col, pct in missing_pct.items() if pct > 40]
    if cols_to_drop:
        df = df.drop(columns=cols_to_drop, errors="ignore")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_file, index=False, encoding="utf-8-sig")

    print(f"Output: {len(df)} rows, {len(df.columns)} columns")
    print(f"Saved: {output_file}")
    print("=" * 70)

    return df


def main():
    clean_car_data()


if __name__ == "__main__":
    main()
