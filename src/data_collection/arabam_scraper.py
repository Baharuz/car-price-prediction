import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import time
import re
import atexit
import pandas as pd
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from datetime import datetime
from pathlib import Path

CATEGORIES = [
    "https://www.arabam.com/ikinci-el/otomobil",
    "https://www.arabam.com/ikinci-el/otomobil?take=50",
]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

RAW_CSV = str(DATA_RAW_DIR / "arabam_raw_genis.csv")
CLEAN_CSV = str(DATA_PROCESSED_DIR / "arabam_temiz_genis.csv")
MIN_LINKS = 2000  # Minimum ilan linki eşiği (hedef 2000 ilan)
WORKERS = 3       # Aynı anda kaç worker driver kullanılsın
KEEP_QUERY_PARAMS = True

def setup_driver():
    try:
        uc.Chrome.__del__ = lambda self: None
    except:
        pass
    
    opts = uc.ChromeOptions()
    opts.add_argument("--start-maximized")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--disable-web-resources")
    opts.page_load_strategy = 'eager'  # Daha hızlı yükleme
    opts.add_experimental_option("prefs", {"profile.managed_default_content_settings.images": 2})
    
    try:
        driver = uc.Chrome(options=opts)
        driver.set_page_load_timeout(30)  # Timeout'u artırdık
        atexit.register(lambda: safe_quit(driver))
        print("✓ Chrome driver başarıyla başlatıldı")
        return driver
    except Exception as e:
        print(f"❌ Chrome driver başlatılamadı: {e}")
        raise

def safe_quit(driver):
    try:
        driver.quit()
    except:
        pass


# Thread-local driver, her worker aynı driver'ı yeniden kullanır
_thread_local = threading.local()
_all_thread_drivers = []


def get_thread_driver():
    driver = getattr(_thread_local, "driver", None)
    if driver is None:
        driver = setup_driver()
        _thread_local.driver = driver
        _all_thread_drivers.append(driver)
    return driver


def close_all_thread_drivers():
    for drv in list(_all_thread_drivers):
        safe_quit(drv)
    _all_thread_drivers.clear()

# ============ PAGINATION & LOADING ============
def collect_all_links(driver, max_pages: int = 200):
    """Sayfa sayfa gezip ilan linklerini toplayıp döndür."""
    all_links = []
    seen = set()
    current_page = 1
    no_change = 0
    
    while current_page <= max_pages and no_change < 3:
        print(f"   → Sayfa {current_page} taranıyor...")
        
        # Sayfayı scroll et (lazy loading için)
        try:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(0.5)  
        except:
            pass
        
        # Sayfa içi linkleri topla
        page_links = get_all_car_links(driver)
        before = len(seen)
        for l in page_links:
            if l not in seen:
                seen.add(l)
                all_links.append(l)
        after = len(seen)
        print(f"   → Bu sayfada yeni {after - before} link eklendi, toplam {after}")
        
        if len(all_links) >= MIN_LINKS:
            print(f"   ✓ Hedefe ulaşıldı: {len(all_links)} >= {MIN_LINKS}")
            break
        
        # Sonraki sayfaya geç
        next_clicked = False
        try:
            next_sel_order = [
                "a[rel='next']",
                "a.next",
                ".pagination a[rel='next']",
            ]
            for sel in next_sel_order:
                try:
                    btn = driver.find_element(By.CSS_SELECTOR, sel)
                    if btn and btn.is_displayed():
                        driver.execute_script("arguments[0].scrollIntoView(true);", btn)
                        time.sleep(0.2)
                        driver.execute_script("arguments[0].click();", btn)
                        next_clicked = True
                        print(f"   ✓ Sonraki sayfaya geçiliyor...")
                        time.sleep(0.8)  # Hızlandırıldı
                        break
                except:
                    continue
        except:
            pass
        
        if not next_clicked:
            # URL ile deneyelim (arabam.com pagination formatı)
            try:
                current_page += 1
                # Arabam.com formatı: /ikinci-el/otomobil?page=2
                base = re.sub(r"[?].*$", "", driver.current_url)
                new_url = f"{base}?page={current_page}"
                driver.get(new_url)
                print(f"   ✓ Sayfa {current_page} URL ile yüklendi")
                time.sleep(1.5)
                next_clicked = True
            except:
                print("   ⚠ Sonraki sayfa açılamadı, duruluyor")
                break
        else:
            current_page += 1
        
        # İlerleme yoksa say
        if after == before:
            no_change += 1
        else:
            no_change = 0
    
    print(f"   → Tüm sayfalarda toplanan benzersiz link: {len(all_links)}")
    return all_links


def get_all_car_links(driver):
    """Tüm araç ilan linklerini topla"""
    links = []
    
    def normalize_url(href: str) -> str:
        if not href:
            return ""
        if KEEP_QUERY_PARAMS:
            href = re.sub(r"#.*$", "", href)
        else:
            href = re.sub(r"[?#].*$", "", href)
        if href.startswith("/"):
            return f"https://www.arabam.com{href}"
        return href
    
    # Arabam.com ilan selectors (ilan detayına giden anchorlar)
    selectors = [
        "a[href*='/ilan/']",  # En geniş selector
        "a[href^='/ilan/']",
        "tr a[href*='/ilan/']",
        ".listing-text a",
        "[data-id] a",
    ]
    
    for sel in selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, sel)
            print(f"   → {sel} ile {len(elements)} link bulundu")
            for el in elements:
                try:
                    href = el.get_attribute("href")
                    if not href:
                        continue
                    if href.lower().startswith("javascript") or href in ["#", ""]:
                        continue
                    if "/ilan/" in href or "/otomobil/" in href:
                        links.append(normalize_url(href))
                except:
                    continue
        except:
            continue
    
    unique_links = list(dict.fromkeys(links))
    print(f"   → Normalize sonrası benzersiz link: {len(unique_links)}")
    return unique_links


# ============ EXTRACTION FUNCTIONS ============
def extract_car_details(driver):
    """Araç ilan detaylarını çek"""
    details = {
        "Marka": "N/A",
        "Seri": "N/A",
        "Model": "N/A",
        "Model_Versiyon": "N/A",
        "Yil": "N/A",
        "KM": "N/A",
        "Renk": "N/A",
        "Fiyat": "N/A",
        "Tarih": "N/A",
        "Motor": "N/A",
        "Motor_Gucu": "N/A",
        "Vites": "N/A",
        "Yakit": "N/A",
        "Kabin": "N/A",
        "Durumu": "N/A",
        "Cekis": "N/A",
        "Garanti": "N/A",
        "Takas": "N/A",
        "Plaka_Uyruk": "N/A",
    }
    
    try:
        # Model bilgisi (başlık)
        title_selectors = ["h1", ".classified-detail-title", "h1.title", "[itemprop='name']"]
        for sel in title_selectors:
            try:
                title_el = driver.find_element(By.CSS_SELECTOR, sel)
                title_text = title_el.text.strip()
                details["Model"] = title_text
                # Başlıktan marka/seri ayrıştırma denemesi
                title_parts = title_text.split()
                if len(title_parts) >= 1:
                    details["Marka"] = title_parts[0]
                if len(title_parts) >= 2:
                    details["Seri"] = title_parts[1]
                if len(title_parts) >= 3:
                    details["Model_Versiyon"] = " ".join(title_parts[2:])
                break
            except:
                continue
        
        # Fiyat - Tüm olası yöntemlerle çek
        try:
            # Yöntem 1: Geniş selector araması
            price_found = False
            for sel in ["*[class*='price']", "*[class*='fiyat']", "h2", "h3", "span", "div"]:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, sel)
                    for el in elements:
                        txt = el.text.strip()
                        # Fiyat formatı: 500.000 TL veya 1.250.000 ₺
                        if re.search(r'\d{2,3}(?:[.,]\d{3})+\s*(?:TL|₺)', txt):
                            details["Fiyat"] = txt
                            price_found = True
                            break
                    if price_found:
                        break
                except:
                    continue
            
            # Yöntem 2: Body text'ten agresif regex
            if not price_found:
                body_text = driver.find_element(By.TAG_NAME, "body").text
                # Fiyat pattern'i: 500.000 TL, 1.250.000 ₺, vb.
                matches = re.findall(r'(\d{2,3}(?:[.,]\d{3})+)\s*(?:TL|₺)', body_text)
                if matches:
                    # En yüksek değeri al (genelde gerçek fiyat)
                    prices = []
                    for m in matches:
                        clean = m.replace('.', '').replace(',', '')
                        try:
                            prices.append((int(clean), m))
                        except:
                            pass
                    if prices:
                        prices.sort(reverse=True)
                        details["Fiyat"] = f"{prices[0][1]} TL"
        except:
            pass
        
        # Tüm property'leri al (Yıl, KM, Renk vb.)
        try:
            body_text = driver.find_element(By.TAG_NAME, "body").text
            
            # Yıl
            year_match = re.search(r'(?:Model|Yıl)[\s:]*(\d{4})', body_text)
            if year_match:
                details["Yil"] = year_match.group(1)
            
            # KM
            km_match = re.search(r'(\d{1,3}(?:[.,]\d{3})*)\s*km', body_text, re.IGNORECASE)
            if km_match:
                details["KM"] = km_match.group(1).replace('.', '').replace(',', '')
            
            # Renk
            colors = ["Beyaz", "Siyah", "Gri", "Mavi", "Kırmızı", "Gümüş", "Yeşil", "Sarı", "Turuncu", "Kahverengi", "Mor"]
            for color in colors:
                if color.lower() in body_text.lower():
                    details["Renk"] = color
                    break
            
            # Motor tipi (cc)
            motor_match = re.search(r'(\d{3,4})\s*(?:cc|CC)', body_text)
            if motor_match:
                details["Motor"] = motor_match.group(1)

            # Motor gücü (hp)
            hp_match = re.search(r'(\d{2,3})\s*(?:hp|HP|bg|beygir)', body_text)
            if hp_match:
                details["Motor_Gucu"] = hp_match.group(1)
            
            # Vites tipi
            if re.search(r'\b(?:otomatik|automatic)\b', body_text, re.IGNORECASE):
                details["Vites"] = "Otomatik"
            elif re.search(r'\b(?:manuel|manual|manual)\b', body_text, re.IGNORECASE):
                details["Vites"] = "Manuel"
            
            # Yakıt türü
            if re.search(r'\b(?:benzin|gasoline|petrol)\b', body_text, re.IGNORECASE):
                details["Yakit"] = "Benzin"
            elif re.search(r'\b(?:dizel|diesel)\b', body_text, re.IGNORECASE):
                details["Yakit"] = "Dizel"
            elif re.search(r'\b(?:hibrit|hybrid)\b', body_text, re.IGNORECASE):
                details["Yakit"] = "Hibrit"
            elif re.search(r'\b(?:elektrik|electric|lpg)\b', body_text, re.IGNORECASE):
                details["Yakit"] = "Elektrik/LPG"
            
            # Kabin tipi
            kabin_map = {
                "sedan": "Sedan",
                "suv": "SUV",
                "haçback": "Hatchback",
                "hatchback": "Hatchback",
                "kamyonet": "Kamyonet",
                "van": "Van",
                "coupe": "Coupe",
                "cabrio": "Cabrio",
                "station": "Station Wagon",
            }
            for key, val in kabin_map.items():
                if key in body_text.lower():
                    details["Kabin"] = val
                    break

            # Çekiş
            cekis_map = {
                "önden": "Önden Çekiş",
                "arkadan": "Arkadan Çekiş",
                "4x4": "4x4",
                "awd": "4x4",
                "4wd": "4x4",
            }
            for key, val in cekis_map.items():
                if key in body_text.lower():
                    details["Cekis"] = val
                    break
            
            # Durumu
            if re.search(r'\b(?:ilk sahibi|1. sahibi)\b', body_text, re.IGNORECASE):
                details["Durumu"] = "İlk Sahibi"
            elif re.search(r'\b(?:hasar|kazalı|hasarlı)\b', body_text, re.IGNORECASE):
                details["Durumu"] = "Hasarlı"
            elif re.search(r'\b(?:garaj|temiz|bakımlı)\b', body_text, re.IGNORECASE):
                details["Durumu"] = "Temiz"
            else:
                details["Durumu"] = "Normal"

            # Garanti / takas / plaka
            if re.search(r'garanti', body_text, re.IGNORECASE):
                details["Garanti"] = "Var"
            if re.search(r'takas', body_text, re.IGNORECASE):
                details["Takas"] = "Var"
            plaka_match = re.search(r'(tr|yabancı|foreign)', body_text, re.IGNORECASE)
            if plaka_match:
                details["Plaka_Uyruk"] = plaka_match.group(1).upper()
            
            # İlan tarihi / Kalma süresi
            date_patterns = [
                r'(\d{1,2})\s*(?:gün|gun)\s*(?:önce|once)',
                r'(\d{1,2})\s*saat\s*(?:önce|once)',
                r'(\d{1,2}[./]\d{1,2}[./]\d{2,4})',
            ]
            for pattern in date_patterns:
                match = re.search(pattern, body_text, re.IGNORECASE)
                if match:
                    details["Tarih"] = match.group(0)
                    break
        except:
            pass
        
        # Tablolardan detay çek
        try:
            rows = driver.find_elements(By.CSS_SELECTOR, "tr, .property-row, .detail-row")
            for row in rows:
                text = row.text.lower()
                # Tablo satırından anahtar-değer çıkarımı
                parts = row.text.split("\n")
                if len(parts) >= 2:
                    key = parts[0].strip().lower()
                    val = parts[1].strip()
                    def set_if_na(field, value):
                        if details.get(field, "N/A") == "N/A" and value:
                            details[field] = value
                    if "marka" in key:
                        set_if_na("Marka", val)
                    elif "seri" in key:
                        set_if_na("Seri", val)
                    elif "model" in key:
                        set_if_na("Model_Versiyon", val)
                    elif "motor gücü" in key or "beygir" in key:
                        set_if_na("Motor_Gucu", re.sub(r'[^\d]', '', val))
                    elif "motor hacmi" in key:
                        set_if_na("Motor", re.sub(r'[^\d]', '', val))
                    elif "çekiş" in key:
                        set_if_na("Cekis", val)
                    elif "garanti" in key:
                        set_if_na("Garanti", val)
                    elif "takas" in key:
                        set_if_na("Takas", val)
                    elif "plaka" in key or "uyruk" in key:
                        set_if_na("Plaka_Uyruk", val)
                if 'yıl' in text or 'model' in text:
                    year_match = re.search(r'\d{4}', row.text)
                    if year_match and details["Yil"] == "N/A":
                        details["Yil"] = year_match.group(0)
                elif 'km' in text or 'kilometre' in text:
                    km_match = re.search(r'(\d{1,3}(?:[.,]\d{3})*)', row.text)
                    if km_match and details["KM"] == "N/A":
                        details["KM"] = km_match.group(1).replace('.', '').replace(',', '')
                elif 'renk' in text:
                    for color in colors:
                        if color.lower() in row.text.lower() and details["Renk"] == "N/A":
                            details["Renk"] = color
                            break
        except:
            pass
        
    except Exception as e:
        print(f"   ⚠ Detay çekme hatası: {e}")
    
    return details


# ============ MAIN SCRAPING ============
def scrape_all():
    """Arabam.com: Tüm ilanları yükle, linkleri topla, detayları çek"""
    driver = setup_driver()
    try:
        all_links = []
        
        for idx, url in enumerate(CATEGORIES, 1):
            print(f"🌍 Kategori {idx}/{len(CATEGORIES)} açılıyor: {url}")
            try:
                driver.get(url)
                time.sleep(1)
            except Exception as e:
                print(f"❌ Sayfa yüklenirken hata: {e}")
                print("   Tekrar denemesi yapılıyor...")
                try:
                    # Driver'ı yeniden başlat
                    safe_quit(driver)
                    time.sleep(2)
                    driver = setup_driver()
                    driver.get(url)
                    time.sleep(1)
                except Exception as e2:
                    print(f"❌ Hata tekrarladı, kategori atlanıyor: {e2}")
                    continue
            
            # Cookie/KVKK kabul (sadece ilk kategoride)
            if idx == 1:
                try:
                    cookie_selectors = [
                        "button[class*='accept']",
                        "button[class*='cookie']",
                        ".cookie-accept",
                        "#cookieAccept",
                    ]
                    for sel in cookie_selectors:
                        try:
                            btn = WebDriverWait(driver, 3).until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, sel))
                            )
                            driver.execute_script("arguments[0].click();", btn)
                            print("✓ Cookie kabul edildi")
                            break
                        except:
                            continue
                except:
                    pass
            
            print(f"\n📋 Kategori {idx} linkler toplanıyor...")
            links = collect_all_links(driver, max_pages=200)
            all_links.extend(links)
            print(f"   → Kategori {idx} toplam: {len(links)} link")
        
        # Tüm kategorilerden toplananları tekilleştir
        all_links = list(dict.fromkeys(all_links))
        links = all_links
        print(f"\n✅ Tüm kategorilerde toplam {len(links)} benzersiz ilan linki bulundu.")
        
        if not links:
            print("❌ Link bulunamadı, çıkılıyor")
            return
        if len(links) < MIN_LINKS:
            print(f"⚠ Hedeften az link bulundu: {len(links)} < {MIN_LINKS}")
            user_input = input(f"{len(links)} ilan bulundu. Scraping yapılsın mı? (E/H): ")
            if user_input.lower() not in ['e', 'evet', 'yes', 'y']:
                print("❌ Scraping iptal edildi.")
                return
        
        print("\n🔍 İlan detayları paralel çekiliyor...")
        rows = []

        def scrape_link(link, idx, total):
            driver_local = get_thread_driver()
            try:
                driver_local.get(link)
                time.sleep(0.25)
                details_local = extract_car_details(driver_local)
                details_local["_meta_index"] = idx
                details_local["_meta_link"] = link
                print(f"[{idx}/{total}] {details_local['Model'][:40]}... | {details_local['Fiyat']}")
                return details_local
            except Exception as e:
                print(f"[{idx}/{total}] Detay çekme hatası: {e}")
                return None

        with ThreadPoolExecutor(max_workers=WORKERS) as executor:
            futures = {executor.submit(scrape_link, link, idx, len(links)): link for idx, link in enumerate(links, 1)}
            for future in as_completed(futures):
                res = future.result()
                if res:
                    rows.append(res)
        
        if rows:
            df = pd.DataFrame(rows)
            # Meta sütunları düşür
            if '_meta_index' in df.columns:
                df = df.sort_values('_meta_index')
                df = df.drop(columns=['_meta_index', '_meta_link'], errors='ignore')
            df.to_csv(RAW_CSV, index=False, encoding="utf-8-sig")
            print(f"\n✓ RAW kaydedildi: {RAW_CSV} ({len(rows)} ilan)")
        else:
            print("❌ Hiç veri çekilemedi")
    finally:
        safe_quit(driver)
        close_all_thread_drivers()


# ============ CLEANING ============
def clean_and_save():
    print(f"\n🧹 TEMİZLİK MODU BAŞLATILIYOR ({RAW_CSV})...")
    try:
        df = pd.read_csv(RAW_CSV)
    except FileNotFoundError:
        print("❌ Raw CSV bulunamadı, önce scraping yapın.")
        return
    
    # 1. Fiyat temizleme
    def clean_price(val):
        if pd.isna(val) or val == "N/A":
            return None
        clean_str = re.sub(r'[^\d]', '', str(val))
        try:
            return float(clean_str)
        except:
            return None
    
    df['Fiyat_Clean'] = df['Fiyat'].apply(clean_price)
    
    # 2. KM temizleme
    def clean_km(val):
        if pd.isna(val) or val == "N/A":
            return None
        clean_str = re.sub(r'[^\d]', '', str(val))
        try:
            return int(clean_str)
        except:
            return None
    
    df['KM_Clean'] = df['KM'].apply(clean_km)
    
    # 3. Yıl temizleme
    def clean_year(val):
        if pd.isna(val) or val == "N/A":
            return None
        try:
            year = int(str(val).strip())
            if 1980 <= year <= 2025:
                return year
        except:
            pass
        return None
    
    df['Yil_Clean'] = df['Yil'].apply(clean_year)

    # 4. Motor hacmi (cc) çıkarımı
    def clean_motor_cc(val):
        if pd.isna(val) or val == "N/A":
            return None
        m = re.search(r'(\d{3,4})', str(val))
        if m:
            try:
                return int(m.group(1))
            except:
                return None
        return None

    df['Motor_CC'] = df.get('Motor', pd.Series(dtype=str)).apply(clean_motor_cc)

    # 5. Motor gücü (hp)
    def clean_hp(val):
        if pd.isna(val) or val == "N/A":
            return None
        m = re.search(r'(\d{2,3})', str(val))
        if m:
            try:
                return int(m.group(1))
            except:
                return None
        return None

    df['Motor_HP'] = df.get('Motor_Gucu', pd.Series(dtype=str)).apply(clean_hp)

    original_len = len(df)
    df = df.dropna(subset=['Fiyat_Clean'])
    df = df[df['Model'] != 'N/A']
    
    print(f"TEMİZLİK RAPORU: {original_len} satırdan {len(df)} satıra düştü.")
    
    # Geniş özellikli çıktı
    final_df = df[
        ['Marka', 'Seri', 'Model', 'Model_Versiyon', 'Yil_Clean', 'KM_Clean', 'Renk', 'Fiyat_Clean', 'Tarih',
         'Motor', 'Motor_CC', 'Motor_HP', 'Vites', 'Yakit', 'Kabin', 'Cekis', 'Durumu', 'Garanti', 'Takas', 'Plaka_Uyruk']
    ]
    final_df.columns = ['Marka', 'Seri', 'Model', 'Model_Versiyon', 'Yil', 'KM', 'Renk', 'Fiyat', 'Tarih',
                        'Motor', 'Motor_CC', 'Motor_HP', 'Vites', 'Yakit', 'Kabin', 'Cekis', 'Durumu', 'Garanti', 'Takas', 'Plaka_Uyruk']
    
    final_df.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")
    print(f"✓ Temiz dosya kaydedildi: {CLEAN_CSV}")
    print(final_df.head(10))



if __name__ == "__main__":
    print("="*60)
    print("ARABAM.COM OTOMOBİL SCRAPER + CLEANER")
    print("="*60)
    
    scrape_all()
    clean_and_save()
    
    print("\n" + "="*60)
    print("🎉 TAMAMLANDI!")
    print("="*60)
