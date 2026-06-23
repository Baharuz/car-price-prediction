import datetime
class Person:
    def __init__(self, isim, tc):
        self.isim = isim
        self.__tc = tc

    @property
    def tc(self):
        return self.__tc
class Doctor(Person):
    def __init__(self, isim, tc, uzmanlik, saat_araligi):
        super().__init__(isim, tc)
        self.uzmanlik = uzmanlik
        self.saat_araligi = saat_araligi
        self.randevular = []

    def bilgi_goster(self):
        print(f"Dr. {self.isim} ({self.uzmanlik})")

    def uygun_saatler(self, talep_edilen_tarih):
        rezerve_edilen = [r.saat for r in self.randevular if r.tarih == talep_edilen_tarih]
        uygun = [saat for saat in self.saat_araligi if saat not in rezerve_edilen]
        return uygun

    def randevulari_goster(self):
        if not self.randevular:
            print(f"Dr. {self.isim} için randevu bulunmamaktadır.")
            return
        sirali_randevular = sorted(self.randevular, key=lambda x: (x.tarih, x.saat))
        for r in sirali_randevular:
            print(f"  - {r.tarih} {r.saat} | Hasta: {r.hasta.isim}")


class Hasta(Person):
    def __init__(self, hasta_id, isim, yas, tc):
        super().__init__(isim, tc)
        self.hasta_id = hasta_id
        self.yas = yas

    def bilgi_goster(self):
        print(f"Hasta: {self.isim}, Yaş: {self.yas}, TC: {self.tc}")


class Randevu:
    def __init__(self, hasta, doktor, tarih, saat):
        self.hasta = hasta
        self.doktor = doktor
        self.bolum = doktor.uzmanlik
        self.tarih = tarih
        self.saat = saat

    def randevu_goster(self):
        print(f" {self.tarih}  {self.saat} | Dr. {self.doktor.isim} ({self.bolum})")


def hasta_ekle():
    print("\n--- YENİ HASTA KAYDI ---")
    try:
        isim = input("Ad Soyad: ").strip().title()
        if not isim: return None
        yas = int(input("Yaş: "))
        tc = input("TC No: ")
        yeni_id = 100 + len(hastalar) + 1
        hasta = Hasta(yeni_id, isim, yas, tc)
        hastalar.append(hasta)
        print(f"✓ {isim} başarıyla sisteme eklendi. ID'niz: {yeni_id}")
        return hasta
    except ValueError:
        print("Hata: Yaş için sayı girmelisiniz!")
        return None


def randevu_al(hasta):
    print("\n--- RANDEVU SİSTEMİ ---")
    print("Mevcut Doktorlar:")
    for i, d in enumerate(doktorlar, 1):
        print(f"{i}. {d.isim} - {d.uzmanlik}")

    try:
        secim = int(input("Doktor No Seçiniz: "))
        if secim < 1 or secim > len(doktorlar):
            print("Geçersiz seçim.")
            return
        secilen_doktor = doktorlar[secim - 1]
    except ValueError:
        print("Hatalı giriş.")
        return

    tarih_str = input("Tarih giriniz (GÜN.AY.YIL, örn: 20.12.2025): ")

    try:
        tarih_obj = datetime.datetime.strptime(tarih_str, "%d.%m.%Y")
        if tarih_obj.date() < datetime.datetime.now().date():
            print("Hata: Geçmiş bir tarihe randevu alamazsınız!")
            return
    except ValueError:
        print("Hata: Geçersiz tarih formatı! Lütfen Gün.Ay.Yıl şeklinde giriniz.")
        return

    musait_saatler = secilen_doktor.uygun_saatler(tarih_str)

    if not musait_saatler:
        print(f"Üzgünüz, Dr. {secilen_doktor.isim} {tarih_str} tarihinde tamamen dolu.")
        return

    print(f"\n{tarih_str} için uygun saatler:")
    for i, saat in enumerate(musait_saatler, 1):
        print(f"{i}. {saat}")

    try:
        s_secim = int(input("Saat Seçiniz: "))
        if s_secim < 1 or s_secim > len(musait_saatler):
            print("Geçersiz saat seçimi.")
            return
        secilen_saat = musait_saatler[s_secim - 1]

        yeni_randevu = Randevu(hasta, secilen_doktor, tarih_str, secilen_saat)
        global_randevular.append(yeni_randevu)
        secilen_doktor.randevular.append(yeni_randevu)

        print(f"\n✓ RANDEVU ONAYLANDI!")
        yeni_randevu.randevu_goster()

    except (ValueError, IndexError):
        print("Hatalı saat seçimi.")


def randevu_iptal(hasta):
    print("\n--- RANDEVU İPTAL ---")
    benim_randevularim = [r for r in global_randevular if r.hasta.hasta_id == hasta.hasta_id]

    if not benim_randevularim:
        print("İptal edilecek randevunuz yok.")
        return

    for i, r in enumerate(benim_randevularim, 1):
        print(f"{i}. {r.tarih} {r.saat} - Dr. {r.doktor.isim}")

    try:
        secim = int(input("Silmek istediğiniz randevu no (İptal için 0): "))
        if secim == 0: return

        silinecek = benim_randevularim[secim - 1]
        global_randevular.remove(silinecek)
        silinecek.doktor.randevular.remove(silinecek)
        print("✓ Randevu başarıyla iptal edildi.")

    except (ValueError, IndexError):
        print("Hatalı seçim.")


def hasta_menu(hasta):
    while True:
        print(f"\n--- HASTA PANELİ: {hasta.isim} ---")
        print("1. Randevu Al")
        print("2. Randevularımı Gör")
        print("3. Randevu İptal Et")
        print("4. Çıkış")

        secim = input("Seçim: ")
        if secim == '1':
            randevu_al(hasta)
        elif secim == '2':
            print("\nAktif Randevularınız:")
            bulundu = False
            for r in global_randevular:
                if r.hasta.hasta_id == hasta.hasta_id:
                    r.randevu_goster()
                    bulundu = True
            if not bulundu: print("Randevunuz yok.")
        elif secim == '3':
            randevu_iptal(hasta)
        elif secim == '4':
            break


def main():
    while True:
        print("\n=== HASTANE SİSTEMİ ===")
        print("1. Hasta Girişi")
        print("2. Doktor Paneli")
        print("3. Çıkış")

        ana_secim = input("Seçim: ")

        if ana_secim == '1':
            print("1. Yeni Kayıt")
            print("2. Mevcut Hasta Girişi")
            alt_secim = input("Seçim: ")

            aktif_hasta = None
            if alt_secim == '1':
                aktif_hasta = hasta_ekle()
            elif alt_secim == '2':
                if not hastalar:
                    print("Sistemde kayıtlı hasta yok.")
                else:
                    for i, h in enumerate(hastalar, 1):
                        print(f"{i}. {h.isim}")
                    try:
                        h_sec = int(input("Hasta seç: "))
                        aktif_hasta = hastalar[h_sec - 1]
                    except:
                        pass

            if aktif_hasta:
                hasta_menu(aktif_hasta)

        elif ana_secim == '2':
            for d in doktorlar:
                print(f"\n--- Dr. {d.isim} Randevu Durumu ---")
                d.randevulari_goster()

        elif ana_secim == '3':
            print("Sistem kapatılıyor...")
            break


hastalar = []
doktorlar = [
    Doctor("Ali Veli", "111", "Kardiyoloji", ["09:00", "09:30", "10:00", "10:30"]),
    Doctor("Ayşe Yılmaz", "222", "Göz", ["13:00", "13:30", "14:00", "15:00"]),
    Doctor("Mehmet Öz", "333", "Dahiliye", ["09:00", "10:00", "11:00", "14:00"])
]
global_randevular = []

if __name__ == "__main__":
    main()