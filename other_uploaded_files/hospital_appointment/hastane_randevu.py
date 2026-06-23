








def randevu_al(hasta):
    if hasta is None:
        print("Hata: Önce hasta kaydı yapmalısınız!")
        return None
    
    print("\n--- RANDEVU AL ---")
    
    # Doktor seçimi
    print("\nDoktorlar:")
    for i, doktor in enumerate(doktorlar, 1):
        print(f"{i}. {doktor.isim} ({doktor.uzmanlik})")
    
    try:
        doc_secim = int(input("Doktor seçin (1-{}): ".format(len(doktorlar))))
        
        if doc_secim < 1 or doc_secim > len(doktorlar):
            print("Geçersiz doktor seçimi!")
            return None
        
        secilen_doktor = doktorlar[doc_secim - 1]
        
        # Bölüm seçimi
        print("\nBölümler: 1-Dahiliye, 2-Göz, 3-KBB")
        bolum_secim = int(input("Bölüm seçin (1-3): "))
        
        if bolum_secim == 1:
            bolum = "Dahiliye"
        elif bolum_secim == 2:
            bolum = "Göz"
        elif bolum_secim == 3:
            bolum = "KBB"
        else:
            print("Geçersiz seçim!")
            return None
        
        # Tarih seçimi
        tarih = input("Tarih (örn: 15.12.2025): ")
        
        # Saat seçimi
        uygun_saatler = secilen_doktor.uygun_saatler()
        
        if not uygun_saatler:
            print("Maalesef bu doktor için uygun saat kalmadı!")
            return None
        
        print("\nUygun Saatler:")
        for i, saat in enumerate(uygun_saatler, 1):
            print(f"{i}. {saat}")
        
        saat_secim = int(input("Saat seçin (1-{}): ".format(len(uygun_saatler))))
        
        if saat_secim < 1 or saat_secim > len(uygun_saatler):
            print("Geçersiz saat seçimi!")
            return None
        
        secilen_saat = uygun_saatler[saat_secim - 1]
        
        # Randevu oluştur
        randevu = Randevu(hasta, secilen_doktor, bolum, tarih, secilen_saat)
        secilen_doktor.randevular.append(randevu)
        randevular.append(randevu)
        
        print(f"✓ Randevu başarıyla oluşturuldu!")
        print(f"   {hasta.isim} -> Dr. {secilen_doktor.isim} | {tarih} {secilen_saat}")
        return randevu
        
    except ValueError:
        print("Hata: Geçersiz giriş!")
        return None


def menu_goster():
    print("\n" + "="*40)
    print("   HASTANE RANDEVU SİSTEMİ")
    print("="*40)
    print("1 - Hasta Girişi")
    print("2 - Doktor Girişi")
    print("3 - Çıkış")
    print("="*40)


def menu_hasta(hasta):
    print("\n" + "="*40)
    print(f"   HOŞ GELDİNİZ {hasta.isim.upper()}")
    print("="*40)
    print("1 - Randevu Al")
    print("2 - Randevularımı Gör")
    print("3 - Bilgilerimi Gör")
    print("4 - Çıkış")
    print("="*40)


def menu_doktor(doktor):
    print("\n" + "="*40)
    print(f"   DOKTOR PANELİ - Dr. {doktor.isim.upper()}")
    print("="*40)
    print("1 - Randevularımı Gör")
    print("2 - Profili Gör")
    print("3 - Çıkış")
    print("="*40)


def hasta_paneli(hasta):
    while True:
        menu_hasta(hasta)
        
        try:
            secim = int(input("Seçiminiz: "))
            
            if secim == 1:
                randevu = randevu_al(hasta)
                
            elif secim == 2:
                print("\n--- RANDEVULARINIZ ---")
                hasta_randevulari = [r for r in randevular if r.hasta.hasta_id == hasta.hasta_id]
                if hasta_randevulari:
                    for r in hasta_randevulari:
                        r.randevu_goster()
                else:
                    print("Henüz randevunuz yok.")
                    
            elif secim == 3:
                print("\n--- BİLGİLERİNİZ ---")
                hasta.bilgi_goster()
                
            elif secim == 4:
                print("Çıkış yapılıyor...")
                break
                
            else:
                print("Geçersiz seçim! (1-4 arası seçin)")
                
        except ValueError:
            print("Hata: Lütfen sayı girin!")


def doktor_paneli(doktor):
    while True:
        menu_doktor(doktor)
        
        try:
            secim = int(input("Seçiminiz: "))
            
            if secim == 1:
                print("\n--- RANDEVULARINIZ ---")
                doktor.randevulari_goster()
                
            elif secim == 2:
                print("\n--- PROFİLİNİZ ---")
                doktor.bilgi_goster()
                
            elif secim == 3:
                print("Çıkış yapılıyor...")
                break
                
            else:
                print("Geçersiz seçim! (1-3 arası seçin)")
                
        except ValueError:
            print("Hata: Lütfen sayı girin!")


# Veri Tabanı (Global)
hastalar = []
doktorlar = [
    Doktor(1, "Ahmet Yılmaz", "Dahiliye", ["09:00", "10:00", "11:00", "14:00", "15:00"]),
    Doktor(2, "Fatma Kara", "Göz", ["10:00", "11:00", "13:00", "14:00", "16:00"]),
    Doktor(3, "Mustafa Demir", "KBB", ["09:30", "10:30", "11:30", "15:00", "16:00"])
]
randevular = []


def main():
    hasta = None
    randevu = None
    while True:
        menu_goster()
        
        try:
            secim = int(input("Seçiminiz: "(doktor(1)-hasta(2)-çıkış(3)): "))
            
            # IF-ELIF-ELSE: Menü kontrolü
            if secim == 1:
                hasta = hasta_ekle()
                
            elif secim == 2:
                randevu = randevu_al(hasta)
                
            elif secim == 3:
                print("\n--- BİLGİLER ---")
                if hasta:
                    hasta.bilgi_goster()
                else:
                    print("Kayıtlı hasta yok!")
                    
                if randevu:
                    randevu.randevu_goster()
                else:
                    print("Kayıtlı randevu yok!")
                    
            elif secim == 4:
                print("Güle güle!")
                break
                
            else:
                print("Geçersiz seçim! (1-4 arası seçin)")
                
        except ValueError:
            print("Hata: Lütfen sayı girin!")

if __name__ == "__main__":
    main()
