import pandas as pd
import re

# Okunacak dosya adı (Senin yüklediğin dosyanın adı)
INPUT_FILE = "medimarktlaptop_temiz.csv" 
# Oluşturulacak temiz dosya adı
OUTPUT_FILE = "mediamarkt_final_egitim_verisi.csv"

def clean_and_fill_data():
    try:
        df = pd.read_csv(INPUT_FILE)
        print(f"Dosya okundu: {len(df)} satır.")
    except FileNotFoundError:
        print(f"HATA: '{INPUT_FILE}' bulunamadı. Lütfen dosya adını kontrol et.")
        return

    # 1. FİYAT TEMİZLEME (6.661 -> 6661 TL gibi hataları ve formatı düzeltir)
    def clean_price(price):
        if pd.isna(price): return None
        val = float(price)
        # Eğer fiyat 1000'den küçükse (örn: 6.661), muhtemelen binlik ayracı hatasıdır, 1000 ile çarp.
        if val < 1000 and val > 0:
            val = val * 1000
        return int(val)

    # 2. ÖZELLİKLERİ BAŞLIKTAN (TITLE) ÇEKME VE DOLDURMA
    def fill_missing_specs(row):
        title = str(row['Title']).upper()
        # Mevcut verileri al
        brand = str(row['Brand']) if pd.notna(row['Brand']) else ""
        cpu = str(row['CPU']) if pd.notna(row['CPU']) else ""
        gpu = str(row['GPU']) if pd.notna(row['GPU']) else ""

        # --- MARKA (BRAND) DOLDURMA ---
        if brand == "nan" or brand == "":
            brands = ["ASUS", "LENOVO", "HP", "APPLE", "CASPER", "MSI", "ACER", "DELL", "HUAWEI", "SAMSUNG", "MONSTER", "EXCALIBUR"]
            for b in brands:
                if b in title:
                    brand = b.capitalize()
                    break

        # --- CPU (İŞLEMCİ) DOLDURMA ---
        # Eğer boşsa veya 'None' ise başlıkta ara
        if cpu == "nan" or cpu == "" or cpu == "None":
            if "CORE ULTRA 9" in title: cpu = "Intel Core Ultra 9"
            elif "CORE ULTRA 7" in title: cpu = "Intel Core Ultra 7"
            elif "CORE ULTRA 5" in title: cpu = "Intel Core Ultra 5"
            elif "CORE 9" in title: cpu = "Intel Core 9"
            elif "CORE 7" in title: cpu = "Intel Core 7"
            elif "CORE 5" in title: cpu = "Intel Core 5"
            elif "I9" in title: cpu = "Intel Core i9"
            elif "I7" in title: cpu = "Intel Core i7"
            elif "I5" in title: cpu = "Intel Core i5"
            elif "I3" in title: cpu = "Intel Core i3"
            elif "RYZEN 9" in title: cpu = "AMD Ryzen 9"
            elif "RYZEN 7" in title: cpu = "AMD Ryzen 7"
            elif "RYZEN 5" in title: cpu = "AMD Ryzen 5"
            elif "RYZEN 3" in title: cpu = "AMD Ryzen 3"
            elif "M1" in title: cpu = "Apple M1"
            elif "M2" in title: cpu = "Apple M2"
            elif "M3" in title: cpu = "Apple M3"
            elif "N100" in title or "N200" in title or "CELERON" in title: cpu = "Intel Celeron/N-Series"
            else: cpu = "Other"

        # --- GPU (EKRAN KARTI) DOLDURMA ---
        if gpu == "nan" or gpu == "" or gpu == "None":
            # RTX serisi mi?
            match = re.search(r'RTX\s*(\d{4})', title)
            if match:
                gpu = f"NVIDIA RTX {match.group(1)}"
            elif "GTX" in title:
                gpu = "NVIDIA GTX Series"
            elif "ARC" in title:
                gpu = "Intel Arc"
            elif "RADEON" in title:
                gpu = "AMD Radeon"
            elif "APPLE" in brand.upper():
                gpu = "Apple Integrated"
            else:
                # Oyun bilgisayarı değilse Dahili Grafik diyelim
                if "GAMING" not in title and "ROG" not in title and "TUF" not in title and "EXCALIBUR" not in title:
                    gpu = "Integrated Graphics"
                else:
                    gpu = "NVIDIA Dedicated (Unknown)"

        return pd.Series([brand, cpu, gpu])

    # İşlemleri Uygula
    df['Price'] = df['Price'].apply(clean_price)
    df[['Brand', 'CPU', 'GPU']] = df.apply(fill_missing_specs, axis=1)

    # Gereksiz/Boş CPU satırlarını temizle (Çok az varsa)
    df = df[df['CPU'] != 'Other']
    
    # Kaydet
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    print(f"\n✅ İŞLEM TAMAM! Dosya oluşturuldu: {OUTPUT_FILE}")
    print(df.head())

if __name__ == "__main__":
    clean_and_fill_data()