import os
import threading
import time
import unittest
from pathlib import Path

from ortak import IKINCI, MotorTesti
from motor.ayarlar import VARSAYILAN, YER_TUTUCU, baglanti_var, yer_tutucu_var
from motor.instagram import Instagram
from motor.isleyici import IstekHatasi
from sahte_instagram import ANAHTAR, HESAP, UNIFIED


class Deneme(MotorTesti):
    def test_varsayilanlar_guvenli(self):
        d = self.motor.durum()
        self.assertEqual((d["kip"], d["deneme"]), ("onay", True))
        a = self.motor.ayarlar()
        self.assertEqual((a["kelime"], a["aralik_sn"], a["saatlik_sinir"]), ("OTODM", 300, 12))

    def test_deneme_acikken_sifir_gonderim_istegi(self):
        self.motor.kip_sec("otomatik")
        for i in range(4):
            self.ig.yorum(f"ornek{i}", "OTODM")
        self.tur(6, ara=301)
        self.assertEqual([k["durum"] for k in self.motor.kisiler()], ["gonderildi"] * 4)
        self.assertTrue(all(k["deneme"] for k in self.motor.kisiler()))
        self.assertEqual(self.ig.giden, [])

    def test_denemedeki_onay_gercekte_gecmez(self):
        self.ig.yorum("bir", "OTODM"), self.ig.yorum("iki", "OTODM")
        self.tur()
        self.motor.onayla("tumu")
        self.tur()  # biri denendi, öteki sırada
        self.gercek()
        self.tur(3, ara=301)
        self.assertEqual(self.ig.giden, [])
        self.assertEqual({k["durum"] for k in self.motor.kisiler()}, {"bekliyor"})
        self.assertIsNone(self.kisi("bir")["ilk_mesaj_zamani"])

    def test_deneme_yolda_acilirsa_ozel_mesaj_gitmez(self):
        self.gercek("otomatik")
        self.ig.yorum("bir", "OTODM")
        asil = self.motor.ig.yoruma_cevap

        def cevap_ve_ac(*a):
            sonuc = asil(*a)
            self.motor.depo.koy("deneme", True)  # başka iş parçacığından basılan düğme
            return sonuc
        self.motor.ig.yoruma_cevap = cevap_ve_ac
        self.tur()
        self.assertEqual([g["uc"] for g in self.ig.giden], ["replies"])


class YerTutucu(MotorTesti):
    """Kullanıcı kendi bağlantısını yazmadan gerçek kişiye mesaj gitmez."""

    def test_baslangic_metinleri(self):
        self.assertIn(YER_TUTUCU, VARSAYILAN["ikinci_mesaj"])
        self.assertFalse(baglanti_var(VARSAYILAN["ilk_mesaj"]))
        ekran = Path(__file__).resolve().parent.parent / "arayuz"
        self.assertIn(YER_TUTUCU, (ekran / "uygulama.js").read_text(encoding="utf-8"))
        ornek = (ekran / "ornek.js").read_text(encoding="utf-8")
        for metin in (VARSAYILAN["ilk_mesaj"], VARSAYILAN["ikinci_mesaj"], *VARSAYILAN["yorum_cevaplari"]):
            self.assertIn(metin, ornek)

    def test_yer_tutucu_taninir(self):
        for m in (YER_TUTUCU, YER_TUTUCU.upper(), "BURAYA KENDİ BAĞLANTINI YAZ", "buraya  kendi\nbaglantini yaz",
                  "İşte: Buraya kendi bağlantını yaz https://ornek.com"):
            self.assertTrue(yer_tutucu_var(m), m)
        for m in (IKINCI, "Teşekkürler, yakında yazacağım", "", None):
            self.assertFalse(yer_tutucu_var(m), m)

    def test_deneme_kapatilamaz_nedeni_ve_yolu_soylenir(self):
        self.ig.yorum("bir", "OTODM")
        self.tur()
        self.motor.onayla("tumu")
        with self.assertRaises(IstekHatasi) as h:
            self.motor.deneme_sec(False)
        self.assertEqual(h.exception.kod, 409)
        for soz in (YER_TUTUCU, "Ayarlar", "İkinci mesaj"):
            self.assertIn(soz, h.exception.mesaj)
        self.assertTrue(self.motor.deneme)
        self.assertEqual(self.kisi("bir")["durum"], "sirada")  # reddedilen istek hiçbir şeyi değiştirmez
        self.tur(3, ara=301)
        self.assertEqual(self.ig.giden, [])

    def test_baglanti_yazilinca_kapanir(self):
        self.motor.ayar_kaydet({"ikinci_mesaj": IKINCI})
        self.motor.deneme_sec(False)
        self.assertFalse(self.motor.deneme)

    def test_deneme_kapaliyken_yer_tutucu_kaydedilemez(self):
        self.gercek()
        with self.assertRaises(IstekHatasi):
            self.motor.ayar_kaydet({"ikinci_mesaj": VARSAYILAN["ikinci_mesaj"]})
        self.assertEqual(self.motor.ayarlar()["ikinci_mesaj"], IKINCI)
        self.motor.deneme_sec(True)
        self.motor.ayar_kaydet({"ikinci_mesaj": VARSAYILAN["ikinci_mesaj"]})

    def test_kayitli_metinler_yeni_surumde_degismez(self):
        eski = {"kelime": "REHBER", "yorum_cevaplari": ["Eski cevap"], "ilk_mesaj": "Eski ilk mesaj",
                "ikinci_mesaj": "Bağlantısız eski ikinci mesaj", "aralik_sn": 600, "saatlik_sinir": 5}
        self.motor.depo.koy("ayarlar", eski)
        self.motor.depo.koy("deneme", False)
        self.motor = self.ac()
        self.assertEqual((self.motor.ayarlar(), self.motor.deneme), (eski, False))
        self.motor.deneme_sec(True)
        self.motor.deneme_sec(False)  # yer tutucu yoksa bağlantısız metin de geçerlidir
        self.assertFalse(self.motor.deneme)

    def test_ayar_kaydetmeden_gercege_gecmis_eski_kurulum(self):
        """Eski sürümde ayar hiç kaydedilmeden deneme kapatılmış olabilir: yer tutucu kimseye gitmez."""
        self.gercek("otomatik")
        self.ig.yorum("bir", "OTODM")
        self.tur()
        self.ig.cevap("bir")
        self.motor.depo.koy("ayarlar", {})
        self.motor = self.ac()
        self.ig.yorum("iki", "OTODM")
        once = len(self.ig.giden)
        self.tur(3, ara=301)
        self.assertEqual(len(self.ig.giden), once)
        self.assertEqual((self.kisi("bir")["durum"], self.kisi("iki")["durum"]), ("cevap_yazdi", "sirada"))
        hata = self.motor.durum()["son_hata"]
        self.assertIn("Ayarlar", hata["mesaj"])
        self.tur(1, ara=301)
        self.assertEqual(self.motor.durum()["son_hata"], hata)  # kapatılan uyarı her turda geri gelmez
        self.motor.ayar_kaydet({"ikinci_mesaj": IKINCI})
        self.assertIsNone(self.motor.durum()["son_hata"])
        self.tur(2, ara=301)
        self.assertEqual([g["metin"] for g in self.giden("ikinci")], [IKINCI])
        self.assertEqual(self.kisi("iki")["durum"], "gonderildi")


class Akis(MotorTesti):
    def test_onay_kipi_uctan_uca(self):
        self.gercek()
        yid = self.ig.yorum("bir", "otodm istiyorum")
        self.tur(3, ara=301)
        self.assertEqual(self.kisi("bir")["durum"], "bekliyor")
        self.assertEqual(self.ig.giden, [])

        self.motor.onayla([self.kisi("bir")["id"]])
        self.tur()
        self.assertEqual([g["uc"] for g in self.ig.giden], ["replies", "ilk"])
        self.assertEqual(self.ig.giden[1]["alici"], {"comment_id": yid})
        self.assertEqual(self.ig.giden[1]["metin"], VARSAYILAN["ilk_mesaj"])
        self.assertIn(self.ig.giden[0]["metin"], VARSAYILAN["yorum_cevaplari"])
        self.assertEqual(self.kisi("bir")["durum"], "gonderildi")

        self.tur(3, ara=301)  # cevap yokken ikinci mesaj yok
        self.assertEqual(self.giden("ikinci"), [])
        self.ig.cevap("bir")
        self.tur(4, ara=301)
        self.assertEqual(self.kisi("bir")["durum"], "link_gitti")
        self.assertEqual([g["alici"] for g in self.giden("ikinci")], [{"id": "igsid-1"}])
        self.ig.cevap("bir")
        self.tur(3, ara=301)
        self.assertEqual(len(self.giden("ikinci")), 1)
        self.assertEqual(self.motor.durum()["sayac"],
                         {"yazan": 1, "bekleyen": 0, "gonderilen": 1, "cevap_yazan": 1, "hata": 0})

    def test_otomatik_tam_gider_gecen_onaya_duser(self):
        self.gercek("otomatik")
        self.ig.yorum("tam", "OTODM"), self.ig.yorum("gecen", "otodm nedir"), self.ig.yorum("yok", "harika")
        self.tur(4, ara=301)
        self.assertEqual(self.kisi("tam")["durum"], "gonderildi")
        self.assertEqual(self.kisi("gecen")["durum"], "bekliyor")
        self.assertIsNone(self.kisi("yok"))
        self.assertEqual(len(self.giden("ilk")), 1)

    def test_ayni_kisiye_tek_mesaj(self):
        self.gercek("otomatik")
        self.ig.gonderiler.append({**self.ig.gonderiler[0], "id": "m2"})
        for _ in range(3):
            self.ig.yorum("bir", "OTODM")
        self.ig.yorum("bir", "OTODM", gonderi="m2")
        self.tur(3, ara=301)
        self.ig.yorum("bir", "OTODM lütfen")
        self.motor = self.ac()  # yeniden açılış da tekrarlatmaz
        self.tur(3, ara=301)
        self.assertEqual((len(self.giden("replies")), len(self.giden("ilk"))), (1, 1))
        with self.assertRaises(IstekHatasi):
            self.motor.onayla([self.kisi("bir")["id"]])

    def test_once_sordu_sonra_istedi(self):
        self.gercek("otomatik")
        self.ig.yorum("bir", "otodm nedir")
        self.tur()
        yid = self.ig.yorum("bir", "OTODM")
        self.tur()
        self.assertEqual(self.giden("ilk")[0]["alici"], {"comment_id": yid})

    def test_eski_yorum_ve_kendi_yorumumuz_atlanir(self):
        self.gercek("otomatik")
        self.ig.yorum("eski", "OTODM", an=self.saat() - 60)
        self.ig.yorum("ornek.hesap", "OTODM", kimlik=HESAP)
        self.tur(2, ara=301)
        self.assertEqual(self.motor.kisiler(), [])
        self.assertEqual(self.ig.giden, [])

    def test_uzun_aradan_sonra_eskiler_islenmez(self):
        self.tur()
        self.saat.ileri(3600)
        self.ig.yorum("kisa", "OTODM")
        self.motor = self.ac()
        self.tur()
        self.assertIsNotNone(self.kisi("kisa"))
        self.saat.ileri(3 * 86400)
        self.ig.yorum("uzun", "OTODM", an=self.saat() - 86400)
        self.motor = self.ac()
        self.tur()
        self.assertIsNone(self.kisi("uzun"))

    def test_kimligi_gelmeyen_otomatikte_onaya_duser(self):
        self.gercek("otomatik")
        self.ig.yorum("", "OTODM", kimliksiz=True)
        self.tur()
        self.assertEqual(self.motor.kisiler()[0]["durum"], "bekliyor")

    def test_kalabalik_yorum_sayfalari(self):
        for i in range(120):
            self.ig.yorum(f"ornek{i}", "OTODM")
        self.tur()
        self.assertEqual(self.motor.durum()["sayac"]["yazan"], 120)

    def cok_gonderi(self, n=120):
        g = self.ig.gonderiler[0]
        self.ig.gonderiler = [{**g, "id": f"m{i}"} for i in range(1, n + 1)]

    def test_eski_gonderiye_yazan_da_gorulur(self):
        self.cok_gonderi()
        self.gercek("otomatik")
        self.tur()
        self.ig.yorum("eskide", "OTODM", gonderi="m113")
        self.tur()
        self.assertEqual(self.kisi("eskide")["durum"], "gonderildi")

    def test_eski_gonderi_yalniz_sayi_degisince_okunur(self):
        self.cok_gonderi(30)
        self.ig.yorum("bir", "merhaba", gonderi="m20")
        self.tur()
        self.assertIn("m20", self.ig.yorum_okunan)
        self.assertNotIn("m21", self.ig.yorum_okunan)
        self.saat.ileri(601)
        self.ig.yorum_okunan.clear()
        self.tur()
        self.assertEqual(sorted(self.ig.yorum_okunan), sorted(f"m{i}" for i in range(1, 11)))
        self.ig.yorum("iki", "OTODM", gonderi="m20")
        self.tur()
        self.assertIsNotNone(self.kisi("iki"))

    def test_eski_gonderi_okunamazsa_sonraki_turda_yine_denenir(self):
        self.cok_gonderi(30)
        self.tur()
        self.ig.yorum("iki", "OTODM", gonderi="m20")
        for _ in range(11):  # ilk 10 gönderi + m20
            self.ig.hata("comments", "500")
        self.tur()
        self.ig.hatalar.clear()
        self.saat.ileri(700)
        self.tur()
        self.assertIsNotNone(self.kisi("iki"))

    def test_atla(self):
        self.gercek()
        self.ig.yorum("bir", "OTODM")
        self.tur()
        self.motor.atla(self.kisi("bir")["id"])
        with self.assertRaises(IstekHatasi):
            self.motor.onayla("tumu")
        self.tur(2, ara=301)
        self.assertEqual((self.kisi("bir")["durum"], self.ig.giden), ("atlandi", []))

    def test_otomatikten_onaya_donunce_sira_bosalir(self):
        self.gercek("otomatik")
        for i in range(3):
            self.ig.yorum(f"ornek{i}", "OTODM")
        self.tur()
        self.motor.kip_sec("onay")
        self.tur(4, ara=301)
        self.assertEqual(len(self.giden("ilk")), 1)
        self.assertEqual(self.motor.durum()["sayac"]["bekleyen"], 2)

    def test_24_saat_gecince_ikinci_mesaj_gitmez(self):
        self.gercek("otomatik")
        self.ig.yorum("bir", "OTODM")
        self.tur()
        self.ig.cevap("bir", an=self.saat() + 1)
        self.saat.ileri(86400 + 60)
        self.tur()
        self.assertEqual(self.giden("ikinci"), [])
        self.assertIn("24 saat", self.kisi("bir")["hata"])

    def test_7_gunden_eski_yoruma_istek_atilmaz(self):
        self.gercek()
        self.ig.yorum("bir", "OTODM")
        self.tur()
        self.saat.ileri(7 * 86400)
        self.motor.onayla("tumu")
        self.motor.ilk_gonder()
        self.assertEqual(self.ig.giden, [])
        self.assertIn("7 gün", self.kisi("bir")["hata"])


class IkiMesajYok(MotorTesti):
    def test_toplu_onayda_adsiz_kalir_adli_gider(self):
        self.gercek()
        self.ig.yorum("bir", "OTODM"), self.ig.yorum("", "OTODM", kimliksiz=True)
        self.tur()
        self.assertEqual(self.motor.onayla([k["id"] for k in self.motor.kisiler()])["onaylanan"], 1)
        self.tur(3, ara=301)
        self.assertEqual(len(self.giden("ilk")), 1)
        adsiz = self.kisi("")
        self.assertEqual((adsiz["durum"], adsiz["adsiz"], self.kisi("bir")["adsiz"]), ("bekliyor", True, False))

    def test_adsiz_mesaj_aldiktan_sonra_adiyla_yazarsa(self):
        self.gercek()
        yid = self.ig.yorum("", "OTODM", kimliksiz=True)
        self.tur()
        self.motor.onayla([self.kisi("")["id"]])
        self.tur()
        self.motor.kip_sec("otomatik")
        self.ig.yorum("bir", "OTODM", kimlik="igsid-bilinmeyen")
        self.tur(3, ara=301)
        self.assertEqual((len(self.giden("ilk")), len(self.motor.kisiler())), (1, 1))

    def test_adli_bekleyen_kisi_adsiz_yorumundan_mesaj_aldiysa(self):
        self.gercek()
        self.ig.yorum("", "OTODM", kimliksiz=True), self.ig.yorum("bir", "OTODM", kimlik="igsid-bilinmeyen")
        self.tur()
        self.motor.onayla([self.kisi("")["id"]])
        self.tur()
        self.motor.onayla([self.kisi("bir")["id"]])
        self.tur(3, ara=301)
        self.assertEqual((len(self.giden("ilk")), self.kisi("bir")["durum"]), (1, "atlandi"))

    def test_istemeyene_ikinci_gitmez_isteyene_gider(self):
        self.gercek("otomatik")
        for ad, soz in (("bir", "yazma"), ("iki", "evet")):
            self.ig.yorum(ad, "OTODM")
            self.tur(1, ara=301)
            self.ig.cevap(ad)
            self.ig.sohbetler[self.ig.kisi_no(ad)][0]["message"] = soz
        self.tur(3, ara=301)
        self.assertEqual([g["alici"]["id"] for g in self.giden("ikinci")], [self.ig.kisi_no("iki")])
        self.assertIn("istemediğini", self.kisi("bir")["hata"])


class OtomatigeGecis(MotorTesti):
    def test_once_yazan_onaya_sonra_yazan_otomatige(self):
        for once in ("durduruldu", "onay"):
            with self.subTest(once):
                self.doCleanups()
                self.setUp()
                self.gercek(once)
                self.motor.tara()
                self.ig.yorum("eski", "OTODM")
                self.saat.ileri(60)
                self.motor.kip_sec("otomatik")
                self.saat.ileri(5)
                self.motor.kip_sec("otomatik")  # yeniden basmak sınırı kaydırmaz
                self.motor = self.ac()
                self.ig.yorum("yeni", "OTODM")
                self.tur(3, ara=301)
                self.assertEqual((self.kisi("eski")["durum"], self.kisi("yeni")["durum"]), ("bekliyor", "gonderildi"))
                self.assertEqual(len(self.giden("ilk")), 1)


class Hiz(MotorTesti):
    def test_aralik(self):
        self.gercek("otomatik")
        for i in range(3):
            self.ig.yorum(f"ornek{i}", "OTODM")
        self.tur(5)
        self.assertEqual(len(self.giden("ilk")), 1)
        self.saat.ileri(290)
        self.tur()
        self.assertEqual(len(self.giden("ilk")), 1)
        self.saat.ileri(11)
        self.motor = self.ac()  # yeniden açmak beklemeyi sıfırlamaz
        self.tur(2)
        self.assertEqual(len(self.giden("ilk")), 2)

    def test_saatlik_sinir(self):
        self.gercek("otomatik")
        self.motor.ayar_kaydet({"aralik_sn": 120, "saatlik_sinir": 3})
        for i in range(6):
            self.ig.yorum(f"ornek{i}", "OTODM")
        self.tur(10, ara=121)
        self.assertEqual(len(self.giden("ilk")), 3)
        self.saat.ileri(3600)
        self.tur()
        self.assertEqual(len(self.giden("ilk")), 4)

    def test_aralik_depoda_bozulsa_da_120_altina_inmez(self):
        self.gercek("otomatik")
        self.motor.depo.koy("ayarlar", {"aralik_sn": 1, "ikinci_mesaj": IKINCI})
        self.ig.yorum("bir", "OTODM"), self.ig.yorum("iki", "OTODM")
        self.tur(4, ara=20)
        self.assertEqual(len(self.giden("ilk")), 1)


class Hatalar(MotorTesti):
    def hazirla(self, uc, tur, kez=1):
        self.gercek("otomatik")
        self.ig.hata(uc, tur, kez)
        self.ig.yorum("bir", "OTODM")
        self.tur()

    def test_zaman_asiminda_ikinci_kez_gonderilmez(self):
        for tur in ("asim", "500"):
            with self.subTest(tur):
                self.ig.giden.clear()
                ad = "kisi-" + tur
                self.gercek("otomatik")
                self.saat.ileri(301)
                self.ig.hata("ilk", tur)
                self.ig.yorum(ad, "OTODM")
                self.tur()
                self.tur(3, ara=301)
                self.ig.yorum(ad, "OTODM")
                self.motor = self.ac()
                self.tur(2, ara=301)
                self.assertEqual(len(self.giden("ilk")), 1)
                k = self.kisi(ad)
                self.assertEqual(k["durum"], "hata")
                self.assertIn("Belirsiz", k["hata"])
                with self.assertRaises(IstekHatasi):
                    self.motor.onayla([k["id"]])

    def test_yorum_cevabi_belirsizse_yalniz_ozel_mesaj_gider(self):
        self.hazirla("replies", "asim")
        self.assertEqual(self.giden("ilk"), [])
        self.tur(2, ara=61)
        self.assertEqual((len(self.giden("replies")), len(self.giden("ilk"))), (1, 1))

    def test_ikinci_mesaj_belirsizse_tekrar_gitmez(self):
        self.gercek("otomatik")
        self.ig.yorum("bir", "OTODM")
        self.tur()
        self.ig.cevap("bir")
        self.ig.hata("ikinci", "asim")
        self.tur(4, ara=301)
        self.assertEqual(len(self.giden("ikinci")), 1)
        self.assertEqual(self.kisi("bir")["durum"], "hata")

    def test_gonderirken_kapanirsa_tekrar_gitmez(self):
        self.gercek("otomatik")
        self.ig.yorum("bir", "OTODM")
        self.motor.tara()
        self.motor.depo.yaz("UPDATE kisi SET yorum_adimi='tamam', ilk_adimi='denendi'")
        self.motor = self.ac()
        self.tur(3, ara=301)
        self.assertEqual(self.ig.giden, [])
        self.assertIn("Belirsiz", self.kisi("bir")["hata"])

    def test_sinir_izin_anahtar_hatasinda_durur(self):
        for tur, soz in (("oran", "sınır"), ("izin", "izin"), ("anahtar", "anahtar"), ("kisit", "kısıtla")):
            for uc in ("replies", "ilk", "comments", "media"):
                with self.subTest(tur=tur, uc=uc):
                    self.doCleanups()
                    self.setUp()
                    self.hazirla(uc, tur)
                    once = len(self.ig.giden)
                    self.tur(3, ara=301)
                    self.assertEqual(len(self.ig.giden), once)
                    d = self.motor.durum()
                    self.assertEqual(d["kip"], "durduruldu")
                    self.assertIn(soz, d["son_hata"]["mesaj"])
                    self.assertEqual(d["bagli"], tur != "anahtar")

    def test_sinirdan_sonra_kaldigi_yerden_surer(self):
        self.hazirla("ilk", "oran")
        self.assertEqual(self.kisi("bir")["durum"], "sirada")
        self.motor.kip_sec("otomatik")
        self.assertIsNone(self.motor.durum()["son_hata"])
        self.tur()
        self.assertEqual((len(self.giden("replies")), len(self.giden("ilk"))), (1, 2))
        self.assertEqual(self.kisi("bir")["durum"], "gonderildi")

    def test_kisi_hatasi_otekini_durdurmaz(self):
        self.hazirla("ilk", "kisi")
        self.ig.yorum("iki", "OTODM")
        self.tur(2, ara=301)
        self.assertEqual((self.kisi("bir")["durum"], self.kisi("iki")["durum"]), ("hata", "gonderildi"))
        self.motor.onayla([self.kisi("bir")["id"]])  # kesin ret: kullanıcı isterse yeniden denenir
        self.tur(1, ara=301)
        self.assertEqual(self.kisi("bir")["durum"], "gonderildi")

    def test_baglanti_kurulamazsa_kaybolmaz(self):
        self.gercek("otomatik")
        self.ig.yorum("bir", "OTODM")
        self.motor.tara()
        iyi = self.motor.ig
        self.motor.ig = Instagram(ANAHTAR, "http://127.0.0.1:1/v27.0", 0.4)
        self.motor.ilk_gonder()
        self.assertEqual(self.kisi("bir")["durum"], "sirada")
        self.motor.ig = iyi
        self.tur(1, ara=61)
        self.assertEqual(self.kisi("bir")["durum"], "gonderildi")

    def test_durdurma_yoldaki_istegi_bekler(self):
        self.gercek("otomatik")
        self.ig.yorum("bir", "OTODM")
        self.motor.tara()
        t = threading.Thread(target=self.motor.ilk_gonder)
        t.start()
        self.motor.kip_sec("durduruldu")
        adet = len(self.ig.giden)
        t.join()
        time.sleep(0.05)
        self.assertEqual(len(self.ig.giden), adet)


class Anahtar(MotorTesti):
    bagla = False

    def test_yanlis_anahtar_kaydedilmez(self):
        for a in ("YANLIS-ANAHTAR-1", "", None, "kısa", "satir\nEK=1234567"):
            with self.assertRaises(IstekHatasi):
                self.motor.baglan(a)
        self.assertFalse((self.klasor / ".env").exists())
        self.assertFalse(self.motor.durum()["bagli"])

    def test_env_izni_oteki_satirlar_ve_gizlilik(self):
        env = self.klasor / ".env"
        env.write_text("# not\nBASKA=1\nINSTAGRAM_ANAHTARI=\n", encoding="utf-8")
        self.assertEqual(self.motor.baglan(ANAHTAR), {"bagli": True, "hesap": "ornek.hesap"})
        self.assertEqual(env.read_text(encoding="utf-8"), f"# not\nBASKA=1\nINSTAGRAM_ANAHTARI={ANAHTAR}\n")
        if os.name != "nt":
            self.assertEqual(env.stat().st_mode & 0o777, 0o600)
        self.gercek("otomatik")
        self.ig.yorum("bir", "OTODM")
        self.tur()
        self.assertNotIn(ANAHTAR, self.cikti.getvalue())
        self.assertNotIn("bir ", self.cikti.getvalue().replace("bir kişi", ""))
        self.assertNotIn(ANAHTAR.encode(), (self.klasor / "veri" / "otodm.sqlite3").read_bytes())
        self.assertTrue(self.ac().bagli)

    def test_env_elle_doldurulursa_taninir(self):
        (self.klasor / ".env").write_text(f"INSTAGRAM_ANAHTARI={ANAHTAR}\n", encoding="utf-8")
        self.motor.tur()
        self.assertTrue(self.motor.durum()["bagli"])

    def test_anahtar_yenilenir(self):
        self.motor.baglan(ANAHTAR)
        self.tur()
        self.assertNotIn("/refresh_access_token", self.ig.okunan)
        self.saat.ileri(26 * 3600)
        self.tur()
        self.assertIn("SAHTE-YENI-ANAHTAR-9", (self.klasor / ".env").read_text(encoding="utf-8"))
        self.tur()
        self.assertEqual(self.ig.okunan.count("/refresh_access_token"), 1)

    def test_anahtar_yabanci_adrese_gitmez(self):
        for kok in ("https://ornek.com/v27.0", "http://graph.instagram.com/v27.0",
                    "https://graph.instagram.com.ornek.com/v27.0", "https://x@ornek.com/v1",
                    "http://graph.facebook.com/v27.0", "https://graph.facebook.com.ornek.com/v27.0"):
            for anahtar in (ANAHTAR, UNIFIED):
                with self.assertRaises(ValueError):
                    Instagram(anahtar, kok)


class UnifiedAkis(Akis):
    """Aynı akış, Meta'nın yeni (Unified login) anahtarıyla."""
    anahtar = UNIFIED


class UnifiedIkiMesajYok(IkiMesajYok):
    anahtar = UNIFIED


class UnifiedHatalar(Hatalar):
    anahtar = UNIFIED


class UnifiedAnahtar(MotorTesti):
    bagla = False

    def test_resmi_adres_anahtara_gore_secilir(self):
        for anahtar, adres in ((ANAHTAR, "graph.instagram.com"), (UNIFIED, "graph.facebook.com"),
                               ("baska-turlu-1", "graph.facebook.com")):
            p = Instagram(anahtar)._p
            self.assertEqual((p.scheme, p.netloc, p.path), ("https", adres, "/v27.0"))

    def test_yeniden_acilis_dogru_yolu_secer_ve_yenileme_cagrilmaz(self):
        self.assertEqual(self.motor.baglan(UNIFIED), {"bagli": True, "hesap": "ornek.hesap"})
        self.assertEqual(self.motor.hesap["id"], HESAP)
        self.motor = self.ac()
        self.assertTrue(self.motor.bagli and self.motor.ig.unified)
        for _ in range(3):
            self.tur(1, ara=30 * 86400)
        self.assertNotIn("/refresh_access_token", self.ig.okunan)
        self.assertNotIn("/v27.0/me", self.ig.okunan)
        self.assertTrue(self.motor.bagli)

    def test_eski_turden_yeniye_gecis_kisileri_korur(self):
        self.motor.baglan(ANAHTAR)
        self.ig.yorum("bir", "OTODM")
        self.tur()
        self.motor.baglan(UNIFIED)
        self.assertEqual(self.kisi("bir")["durum"], "bekliyor")

    def test_uzun_anahtar(self):
        uzun = "EAA" + "x" * 4000
        self.ig.anahtarlar.add(uzun)
        self.assertTrue(self.motor.baglan(uzun)["bagli"])
        self.assertTrue(self.ac().bagli)

    def hata_mesaji(self, anahtar=UNIFIED):
        with self.assertRaises(IstekHatasi) as h:
            self.motor.baglan(anahtar)
        self.assertFalse((self.klasor / ".env").exists())
        self.assertFalse(self.motor.durum()["bagli"])
        self.assertNotIn(anahtar, h.exception.mesaj + self.cikti.getvalue())
        return h.exception.mesaj

    def test_hesap_yoksa_ya_da_coksa_soylenir(self):
        self.ig.hesaplar = []
        self.assertIn("Takılırsan", self.hata_mesaji())
        self.ig.hesaplar = [{"id": "1", "username": "ornek.a"}, {"id": "2", "username": "ornek.b"}]
        mesaj = self.hata_mesaji()
        self.assertIn("tek hesap", mesaj)
        self.assertNotIn("ornek.", mesaj)

    def test_anahtar_hatalari_ayri_cumle(self):
        self.assertIn("okuyamadı", self.hata_mesaji("BASKA-TUR-KOD-1"))
        self.assertIn("kod 190, alt kod yok", self.cikti.getvalue())
        for tur, soz in (("suresi", "süresi dolmuş"), ("iptal", "artık geçerli değil"), ("izin", "izin"),
                         ("kisi", "Başka tür")):
            with self.subTest(tur):
                self.ig.hata("hesap", tur)
                self.assertIn(soz, self.hata_mesaji())
        self.assertIn("kod 190, alt kod 463", self.cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
