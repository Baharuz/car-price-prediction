# Model Eğitimi İçin Veri Temizleme Stratejisi
# Kategorik: "Bilinmiyor" ile doldur
# Sayısal: Medyan ile doldur (outlier'lardan etkilenmez)
# % 30+ boş: Sil
# 5+ N/A satırlar: Sil

import pandas as pd
import numpy as np

# CSV yükle
df = pd.read_csv('arabam_raw_genis.csv')

original_len = len(df)
original_cols = len(df.columns)

print("\n" + "="*70)
print("🔍 VERİ TEMİZLEME BAŞLANIYOR")
print("="*70)
print(f"Başlangıç: {original_len} satır, {original_cols} sütun\n")

# ============ 1. TEMEL FİLTRELEME ============
# Fiyat sütunu var mı kontrol et
if 'Fiyat' in df.columns:
    df = df.dropna(subset=['Fiyat'])
if 'Model' in df.columns:
    df = df[df['Model'] != 'N/A']

# Fiyat temizle (eğer string ise TL, ₺ kaldır, sayıya dönüştür)
if 'Fiyat' in df.columns:
    # Eğer zaten numeric ise dokunma, string ise temizle
    if df['Fiyat'].dtype == 'object':
        df['Fiyat'] = df['Fiyat'].astype(str).str.replace(r'[^\d]', '', regex=True)
    df['Fiyat'] = pd.to_numeric(df['Fiyat'], errors='coerce')
    df = df[df['Fiyat'] < 20000000].copy()

print(f"1️⃣ Temel filtreleme: {len(df)} satır")

# ============ 2. SÜTUN ADLARINI YENİDEN ADLANDIR ============
df.rename(columns={'Marka': 'Ilan_Sahibi', 'Seri': 'Marka'}, inplace=True)

# ============ 3. EKSIK VERİ ANALİZİ ============
print(f"\n2️⃣ Eksik veri analizi:")
missing_analysis = {}
for col in df.columns:
    col_data = df[col]
    if isinstance(col_data, pd.DataFrame):
        # Aynı isimli birden fazla sütun varsa ilkini al
        col_data = col_data.iloc[:, 0]
    na_count = col_data.isna().sum() + (col_data == 'N/A').sum()
    na_pct = (float(na_count) / len(df)) * 100
    missing_analysis[col] = na_pct
    if na_pct > 0:
        print(f"   {col:20s}: {na_pct:6.1f}% boş ({int(na_count):4d} satır)")

# ============ 4. ÇÜNKÜ FAZLA BOŞ SÜTUNLARI SİL (% 30+) ============
cols_to_drop = [col for col, pct in missing_analysis.items() if pct > 30]
if cols_to_drop:
    print(f"\n3️⃣ % 30+ boş sütunlar siliniyor: {cols_to_drop}")
    df = df.drop(columns=cols_to_drop, errors='ignore')
else:
    print(f"\n3️⃣ % 30+ boş sütun yok")

# ============ 5. KATEGORİK SÜTUNLAR: "BİLİNMİYOR" İLE DOLDUR ============
print(f"\n4️⃣ Kategorik sütunlar doldurulıyor:")
categorical_cols = ['Vites', 'Renk', 'Yakit', 'Kabin', 'Cekis', 'Durumu', 
                    'Plaka_Uyruk', 'Garanti', 'Takas', 'Ilan_Sahibi', 'Marka']

for col in categorical_cols:
    if col in df.columns:
        na_before = df[col].isna().sum() + (df[col] == 'N/A').sum()
        df[col] = df[col].fillna('Bilinmiyor')
        df[col] = df[col].replace('N/A', 'Bilinmiyor')
        na_after = df[col].isna().sum() + (df[col] == 'N/A').sum()
        if na_before > 0:
            print(f"   ✓ {col:20s}: {na_before} → {na_after}")

# ============ 6. SAYISAL SÜTUNLAR: MEDYAN İLE DOLDUR ============
print(f"\n5️⃣ Sayısal sütunlar (MEDYAN) doldurulıyor:")
numeric_cols = ['Motor_CC', 'Motor_HP', 'KM', 'Yil']

for col in numeric_cols:
    if col in df.columns:
        na_before = df[col].isna().sum()
        if na_before > 0:
            # Sayıya dönüştür
            df[col] = pd.to_numeric(df[col], errors='coerce')
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)
            print(f"   ✓ {col:20s}: MEDYAN = {median_val:.0f} ile {na_before} satır dolduruldu")

# ============ 7. ÇOK FAZLA N/A OLAN SATIRLAR SİL (5+ N/A) ============
print(f"\n6️⃣ Satır temizliği (5+ N/A olan satırlar):")
na_per_row = df.isna().sum(axis=1) + (df == 'N/A').sum(axis=1)
rows_with_many_na = (na_per_row >= 5).sum()

if rows_with_many_na > 0:
    print(f"   ⚠️ {rows_with_many_na} satır 5+ eksik veri ile silinecek")
    df = df[na_per_row < 5].copy()
else:
    print(f"   ✓ 5+ eksik veri olan satır yok")

print(f"   Kalan: {len(df)} satır")

# ============ 8. GEREKSİZ SÜTUNLAR SİL ============
print(f"\n7️⃣ Gereksiz sütunlar silinecek:")
cols_to_drop = ['Tarih', 'Motor', 'Motor_Gucu']
existing_cols_to_drop = [col for col in cols_to_drop if col in df.columns]
if existing_cols_to_drop:
    print(f"   Silinen: {existing_cols_to_drop}")
    df = df.drop(columns=existing_cols_to_drop, errors='ignore')

# ============ 9. VERI TÜRÜ DÖNÜŞTÜRMELERİ ============
print(f"\n8️⃣ Veri türü dönüştürmeleri:")
if 'Motor_CC' in df.columns:
    df['Motor_CC'] = df['Motor_CC'].astype(int)
    print(f"   ✓ Motor_CC → int")
if 'Motor_HP' in df.columns:
    df['Motor_HP'] = df['Motor_HP'].astype(int)
    print(f"   ✓ Motor_HP → int")
if 'KM' in df.columns:
    df['KM'] = df['KM'].astype(int)
    print(f"   ✓ KM → int")
if 'Yil' in df.columns:
    df['Yil'] = df['Yil'].astype(int)
    print(f"   ✓ Yil → int")
if 'Fiyat' in df.columns:
    df['Fiyat'] = df['Fiyat'].astype(float)
    print(f"   ✓ Fiyat → float")

# ============ 10. MODELVERSİYON UZUNLUĞU KISlT ============
if 'Model_Versiyon' in df.columns:
    df['Model_Versiyon'] = df['Model_Versiyon'].fillna(df['Model']).str[:80]

# ============ SON RAPOR ============
print(f"\n" + "="*70)
print(f"📊 SONUÇ:")
print(f"="*70)
print(f"Başlangıç:    {original_len:5d} satır, {original_cols:2d} sütun")
print(f"Son:          {len(df):5d} satır, {len(df.columns):2d} sütun")
print(f"Çıkarılan:    {original_len - len(df):5d} satır")
print(f"\n✅ Sütunlar ({len(df.columns)}):")
print(f"   {list(df.columns)}")

# ============ DataFrame BİLGİSİ ============
print(f"\n📋 DataFrame Info:")
print(f"\n{df.info()}")

print(f"\n📈 Sayısal Özet:")
print(df.describe())

print(f"\n🔝 İlk 5 satır:")
print(df.head())

# ============ CSV'YE KAYDET ============
df.to_csv('arabam_temiz_genis.csv', index=False, encoding='utf-8-sig')
print(f"\n✓ Temiz dosya kaydedildi: arabam_temiz_genis.csv")
print("="*70 + "\n")