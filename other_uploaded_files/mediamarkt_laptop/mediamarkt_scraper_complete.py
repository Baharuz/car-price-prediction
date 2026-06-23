"""
MediaMarkt Laptop Scraper + Cleaner
- Tüm "Daha fazla göster" butonlarına tıklayarak ürünleri yükler
- Ürün detaylarına girer (Title, Price, CPU, GPU, RAM, Storage, Brand)
- Verileri çeker, temizler ve CSV'ye kaydeder
- Görselleri beklemez, timeouts yoksayılır; yükleme bitene kadar dener
"""

import time
import re
import atexit
import pandas as pd
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# ============ AYARLAR ============
CATEGORIES = [
    "https://www.mediamarkt.com.tr/tr/category/laptop-504926.html",   # Genel laptop
    "https://www.mediamarkt.com.tr/tr/category/oyun-bilgisayari-90465.html",  # Oyun bilgisayarı
]
RAW_CSV = "mediamarkt_raw.csv"
CLEAN_CSV = "medimarktlaptop_temiz.csv"
MIN_LINKS = 1000  # Minimum ürün linki eşiği; altında ise scraping başlamaz
KEEP_QUERY_PARAMS = True  # True: URL'deki ?query parametrelerini koru (daha fazla link)

# ============ DRIVER SETUP ============
def setup_driver():
    try:
        uc.Chrome.__del__ = lambda self: None
    except:
        pass
    
    opts = uc.ChromeOptions()
    opts.add_argument("--start-maximized")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    # Resimleri yüklemeyerek hızı artır
    opts.add_experimental_option("prefs", {"profile.managed_default_content_settings.images": 2})
    
    driver = uc.Chrome(options=opts)
    driver.set_page_load_timeout(30)
    atexit.register(lambda: safe_quit(driver))
    return driver

def safe_quit(driver):
    try:
        driver.quit()
    except:
        pass

# ============ PARSING (Regex Logic) ============
def parse_specs(full_text, title):
    """
    Ürün metninden özellikleri regex ile ayıklar.
    """
    specs = {"Brand": "N/A", "CPU": "N/A", "GPU": "N/A", "RAM": "N/A", "Storage": "N/A"}
    
    text_lower = (full_text + " " + title).lower()
    
    # 1. MARKALAR
    brands = ["apple", "lenovo", "asus", "hp", "dell", "acer", "msi", "samsung", "huawei", "casper", "monster"]
    for brand in brands:
        if brand in title.lower():
            specs["Brand"] = brand.capitalize()
            break
            
    # 2. CPU (İşlemci)
    cpu_patterns = [
        ("i9", "Intel Core i9"), ("i7", "Intel Core i7"), ("i5", "Intel Core i5"), ("i3", "Intel Core i3"),
        ("intel celeron", "Intel Celeron"), ("n100", "Intel N100"), ("intel core ultra", "Intel Ultra"),
        ("ryzen 9", "AMD Ryzen 9"), ("ryzen 7", "AMD Ryzen 7"), ("ryzen 5", "AMD Ryzen 5"), ("ryzen 3", "AMD Ryzen 3"),
        ("m3 pro", "Apple M3 Pro"), ("m3 max", "Apple M3 Max"), ("m3", "Apple M3"),
        ("m2 pro", "Apple M2 Pro"), ("m2", "Apple M2"), ("m1", "Apple M1"),
    ]
    for key, val in cpu_patterns:
        if key in text_lower:
            specs["CPU"] = val
            break

    # 3. GPU (Ekran Kartı)
    gpu_patterns = [
        ("rtx 4090", "NVIDIA RTX 4090"), ("rtx 4080", "NVIDIA RTX 4080"), 
        ("rtx 4070", "NVIDIA RTX 4070"), ("rtx 4060", "NVIDIA RTX 4060"), ("rtx 4050", "NVIDIA RTX 4050"),
        ("rtx 3080", "NVIDIA RTX 3080"), ("rtx 3070", "NVIDIA RTX 3070"), ("rtx 3060", "NVIDIA RTX 3060"),
        ("rtx 3050", "NVIDIA RTX 3050"), ("gtx 1650", "NVIDIA GTX 1650"),
        ("arc a770", "Intel Arc A770"), ("arc a750", "Intel Arc A750"), ("arc a", "Intel Arc"),
        ("radeon rx 7", "AMD Radeon RX 7000"), ("radeon rx 6", "AMD Radeon RX 6000"), ("radeon rx", "AMD Radeon"),
        ("iris xe", "Intel Iris Xe"), ("iris", "Intel Iris"), ("uhd graphics", "Intel UHD"),
    ]
    for key, val in gpu_patterns:
        if key in text_lower:
            specs["GPU"] = val
            break
    
    # Eğer GPU bulunamadıysa integrated graphics kontrolü yap
    if specs["GPU"] == "N/A":
        if any(word in text_lower for word in ["integrated", "onboard", "built-in", "intel graphics", "amd graphics"]):
            if "intel" in specs["CPU"].lower():
                specs["GPU"] = "Intel Integrated"
            elif "amd" in specs["CPU"].lower():
                specs["GPU"] = "AMD Integrated"
            else:
                specs["GPU"] = "Integrated Graphics"

    # 4. RAM
    ram_match = re.search(r'(\d+)\s*gb\s*(?:ram|bellek|ddr)', title.lower())
    if not ram_match:
        ram_match = re.search(r'(\d+)\s*gb\s*(?:ram|bellek)', text_lower)
    
    if ram_match:
        specs["RAM"] = f"{ram_match.group(1)}GB"

    # 5. STORAGE (SSD)
    ssd_match = re.search(r'(\d+)\s*(gb|tb)\s*(?:ssd|depolama)', text_lower)
    if ssd_match:
        amount = int(ssd_match.group(1))
        unit = ssd_match.group(2)
        if unit == "tb":
            amount *= 1024
        specs["Storage"] = f"{amount}GB"

    return specs

# ============ SCRAPING LOGIC (MEDIAMARKT) ============
def click_load_more_all(driver):
    """Tüm 'Daha fazla göster' butonlarına agresif tıkla - 1000+ ürün için"""
    prev_count = 0
    click_count = 0
    scroll_only_count = 0
    max_attempts = 500  # Daha fazla deneme
    no_change_count = 0
    timeout_count = 0  # Timeout sayacı
    
    while click_count + scroll_only_count < max_attempts and no_change_count < 10:
        # Sona kaydır (timeout'u yoksay)
        try:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        except TimeoutException:
            timeout_count += 1
            print(f"   ⚠ Scroll timeout ({timeout_count}. kez) - devam ediliyor")
            if timeout_count >= 5:
                print(f"   ✓ Çok fazla timeout, sayfa çok ağır - durduruluyor")
                break
        except Exception as e:
            print(f"   ⚠ Scroll hatası: {e}")
        
        time.sleep(1)
        
        # Tüm ürünleri say (farklı selector'lar)
        curr = 0
        for sel in ["[data-test='mms-search-srp-productlist-item']",
                    "div[data-test*='product']",
                    "a[href*='/product/']",
                    ".product-card",
                    "[class*='product-item']"]:
            try:
                curr = len(driver.find_elements(By.CSS_SELECTOR, sel))
                if curr > 0:
                    break
            except:
                continue
        
        if curr > 0:
            print(f"   → {curr} ürün yüklendi")
        
        if curr == prev_count:
            no_change_count += 1
        else:
            no_change_count = 0
        
        # "Daha fazla göster" butonunu ara ve tıkla
        btn_found = False
        selectors = [
            "button[data-test='mms-search-srp-loadmore']",
            "[data-test='mms-search-srp-loadmore']",
            "button[class*='loadmore']",
            "button[class*='load-more']",
            "div[class*='loadmore'] button",
            "button[class*='more']",
            ".load-more button",
        ]
        
        for sel in selectors:
            try:
                btns = driver.find_elements(By.CSS_SELECTOR, sel)
                for btn in btns:
                    try:
                        if btn.is_displayed():
                            try:
                                driver.execute_script("arguments[0].scrollIntoView(true);", btn)
                            except TimeoutException:
                                print(f"   ⚠ ScrollIntoView timeout - direkt tıklanıyor")
                            
                            time.sleep(0.3)
                            
                            try:
                                driver.execute_script("arguments[0].click();", btn)
                            except TimeoutException:
                                print(f"   ⚠ Click timeout - devam ediliyor")
                                timeout_count += 1
                                if timeout_count >= 5:
                                    break
                            
                            click_count += 1
                            print(f"   ✓ Tıklama {click_count}. kez")
                            btn_found = True
                            time.sleep(1.5)
                            break
                    except:
                        continue
                if btn_found:
                    break
            except:
                continue
        
        if not btn_found:
            scroll_only_count += 1
            if scroll_only_count > 20:
                print(f"   ✓ Buton yok, scroll-only devam - sonlandırılıyor")
                break
        
        prev_count = curr


def get_all_product_links(driver):
    """Tüm ürün linklerini topla"""
    links = []
    
    def normalize_product_url(href: str) -> str:
        if not href:
            return ""
        # Fragmente (#...) daima kaldır; query (?) isteğe bağlı
        if KEEP_QUERY_PARAMS:
            href = re.sub(r"#.*$", "", href)
        else:
            href = re.sub(r"[?#].*$", "", href)
        # Ensure absolute URL
        if href.startswith("/"):
            return f"https://www.mediamarkt.com.tr{href}"
        return href
    
    # Farklı selector'ları dene
    selectors = [
        "[data-test='mms-search-srp-productlist-item'] a",
        "div[data-test*='product'] a",
        "a[href*='/product/']",
        ".product-card a",
        "[class*='product-item'] a"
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
                    if "/product/" in href:
                        links.append(normalize_product_url(href))
                except Exception:
                    continue
        except Exception:
            continue
    
    # Dedupe after normalization
    unique_links = list(dict.fromkeys(links))
    print(f"   → Normalize sonrası benzersiz link: {len(unique_links)}")
    return unique_links


def extract_price(driver):
    """MediaMarkt ürün detay sayfasında fiyat çek (meta + görünür)."""
    try:
        meta = driver.find_element(By.CSS_SELECTOR, "meta[property='product:price:amount']")
        val = meta.get_attribute("content")
        if val:
            return val.strip()
    except Exception:
        pass

    selectors = [
        "[data-test='product-price']",
        "[data-test='mms-product-price']",
        "[itemprop='price']",
        ".price",
        "span.price",
    ]
    for sel in selectors:
        try:
            el = driver.find_element(By.CSS_SELECTOR, sel)
            txt = el.text.strip()
            if txt and any(c.isdigit() for c in txt):
                return txt
        except Exception:
            continue
    return "N/A"


def extract_title(driver):
    """Başlık."""
    for sel in ["h1", "[data-test='product-title']", "h1.product-title"]:
        try:
            return driver.find_element(By.CSS_SELECTOR, sel).text.strip()
        except Exception:
            continue
    return "N/A"


def scrape_all():
    """MediaMarkt: Kategorilerden tüm ürünleri yükle, linkleri topla, detayları çek ve RAW_CSV'ye yaz."""
    driver = setup_driver()
    try:
        all_links = []

        for idx, url in enumerate(CATEGORIES, 1):
            print(f"🌍 Kategori {idx}/{len(CATEGORIES)} açılıyor: {url}")
            driver.get(url)

            # Cookie kabul sadece ilk kategoride
            if idx == 1:
                try:
                    btn = WebDriverWait(driver, 6).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-test='pwa-consent-layer-accept-all']"))
                    )
                    driver.execute_script("arguments[0].click();", btn)
                    print("✓ Cookie kabul edildi")
                except Exception:
                    pass

            print("\n📋 Tüm ürünler yükleniyor...")
            click_load_more_all(driver)

            links = get_all_product_links(driver)
            print(f"   → Kategori link sayısı: {len(links)}")
            all_links.extend(links)

        # Tüm kategoriler sonrası dedupe
        all_links = list(dict.fromkeys(all_links))
        print(f"\n✅ Tüm kategorilerde toplam {len(all_links)} benzersiz ürün linki bulundu.")

        # Eşik altındaysa yeniden dene (3 tur)
        attempts = 0
        while len(all_links) < MIN_LINKS and attempts < 3:
            attempts += 1
            print(f"   ⚠ Toplam link {len(all_links)} < {MIN_LINKS}. Tekrar yükleme (deneme {attempts})...")
            for idx, url in enumerate(CATEGORIES, 1):
                print(f"🌍 Yeniden kategori yükleniyor {idx}/{len(CATEGORIES)}: {url}")
                driver.get(url)
                click_load_more_all(driver)
                links = get_all_product_links(driver)
                print(f"   → Kategori link sayısı: {len(links)}")
                all_links.extend(links)
            all_links = list(dict.fromkeys(all_links))
            print(f"   → Tekrar sonrası toplam benzersiz link: {len(all_links)}")

        if not all_links:
            print("❌ Link bulunamadı, çıkılıyor")
            return
        if len(all_links) < MIN_LINKS:
            print(f"❌ Yetersiz link: {len(all_links)} < {MIN_LINKS}. Scraping başlamadı.")
            return

        print("\n🔍 Detaylar çekiliyor...")
        rows = []
        for i, link in enumerate(all_links, 1):
            try:
                print(f"[{i}/{len(all_links)}] ", end="")
                driver.get(link)
                # Görselleri bekleme; ufak bekleme yeterli
                time.sleep(0.6)

                title = extract_title(driver)
                price = extract_price(driver)
                try:
                    body_text = driver.find_element(By.TAG_NAME, "body").text
                except Exception:
                    body_text = ""
                specs = parse_specs(body_text, title)

                rows.append({
                    "Title": title,
                    "Brand": specs.get("Brand", "N/A"),
                    "CPU": specs.get("CPU", "N/A"),
                    "GPU": specs.get("GPU", "N/A"),
                    "RAM": specs.get("RAM", "N/A"),
                    "Storage": specs.get("Storage", "N/A"),
                    "Price": price,
                })
                print(f"{title[:35]}... | {price}")
            except Exception as e:
                print(f"Hata: {e}")
                continue

        if rows:
            df = pd.DataFrame(rows)
            df.to_csv(RAW_CSV, index=False, encoding="utf-8-sig")
            print(f"\n✓ RAW kaydedildi: {RAW_CSV} ({len(rows)} ürün)")
        else:
            print("❌ Hiç veri çekilemedi")
    finally:
        safe_quit(driver)

# ============ CLEANING LOGIC ============
def clean_and_save():
    print(f"\n🧹 TEMİZLİK MODU BAŞLATILIYOR ({RAW_CSV})...")
    try:
        df = pd.read_csv(RAW_CSV)
    except FileNotFoundError:
        print("❌ Raw CSV bulunamadı, önce scraping yapın.")
        return

    # 1. Fiyat Temizleme (TL, nokta, virgül kaldırma)
    def clean_price_fn(val):
        if pd.isna(val) or val == "N/A": return None
        # Sayı olmayan her şeyi sil, sadece rakam kalsın (Vatan formatı: 39.999)
        clean_str = re.sub(r'[^\d]', '', str(val)) 
        try:
            return float(clean_str)
        except:
            return None

    df['Price_Clean'] = df['Price'].apply(clean_price_fn)
    
    # 2. Gereksiz Verileri Atma (Price olmayanlar)
    original_len = len(df)
    df = df.dropna(subset=['Price_Clean'])
    df = df[df['CPU'] != 'N/A'] # İşlemcisi okunamayanları at (genelde aksesuar vs olabilir)
    
    print(f"TEMİZLİK RAPORU: {original_len} satırdan {len(df)} satıra düştü.")
    
    # 3. Son Düzenleme
    final_df = df[['Title', 'Brand', 'CPU', 'GPU', 'RAM', 'Storage', 'Price_Clean']]
    final_df.columns = ['Title', 'Brand', 'CPU', 'GPU', 'RAM', 'Storage', 'Price'] # Kolon adını düzelt
    
    # Kaydet
    final_df.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")
    print(f"✓ Temiz dosya kaydedildi: {CLEAN_CSV}")
    print(final_df.head())

# ============ MAIN ============
if __name__ == "__main__":
    print("="*60)
    print("MEDIAMARKT LAPTOP SCRAPER + CLEANER")
    print("="*60)

    scrape_all()
    clean_and_save()

    print("\n" + "="*60)
    print("🎉 TAMAMLANDI!")
    print("="*60)