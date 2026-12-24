"""Yanlış kişiye, iki kez ya da izinsiz mesaj arayan kenar durumlar.

Koşum: python3 testler/uctan_uca/kenar_durumlari.py
Gerçek HTTP ve SQLite; Instagram ile saat sahte.
"""
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

for ust in (1, 2):  # testler/ ve proje kökü
    sys.path.insert(0, str(Path(__file__).resolve().parents[ust]))

from motor import ayarlar as A  # noqa: E402
from motor.eslesme import esles  # noqa: E402
from motor.depo import Depo  # noqa: E402
from motor.isleyici import IstekHatasi, Motor  # noqa: E402
from motor.ortam import EnvDosyasi  # noqa: E402
from ortak import ANAHTAR, MotorTesti  # noqa: E402

GUN = 86400


class Kenar(MotorTesti):
    def test_kimligi_gelmeyen_ayni_kisi_iki_mesaj_almaz(self):
        """Instagram yazanı bildirmezse iki yorum iki ayrı kişi görünür; 'hepsine gönder' iki mesaj atar mı?"""
        self.gercek()
        self.ig.yorum("", "OTODM", kimliksiz=True)
        self.ig.yorum("", "OTODM lütfen", kimliksiz=True)
        self.tur()
        with self.assertRaises(IstekHatasi) as h:  # toplu gönderime girmez, nedeni söylenir
            self.motor.onayla("tumu")
        self.assertIn("Tek tek onayla", h.exception.mesaj)
        self.tur(4, ara=400)
        self.assertEqual(self.ig.giden, [])
        self.motor.onayla([self.motor.kisiler()[0]["id"]])
        self.tur(4, ara=400)
        self.assertEqual(len(self.giden("ilk")), 1)

    def test_kimligi_gelmeyen_kisiye_ikinci_mesaj_bir_kez(self):
        self.gercek()
        self.ig.yorum("", "OTODM", kimliksiz=True)
        self.ig.yorum("", "OTODM lütfen", kimliksiz=True)
        self.tur()
        for k in self.motor.kisiler():  # ikisi de tek tek onaylandı; alıcı kimliği aynı döner
            self.motor.onayla([k["id"]])
        self.tur(4, ara=400)
        self.ig.sohbetler.setdefault("igsid-bilinmeyen", []).insert(0, {
            "id": "mes-x", "created_time": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(self.saat())),
            "from": {"id": "igsid-bilinmeyen"}, "message": "evet"})
        self.tur(4, ara=130)
        self.assertEqual(len(self.giden("ikinci")), 1)

    def test_olumsuz_cevaba_ikinci_mesaj(self):
        """'istemiyorum' diyene ikinci mesaj gitmez."""
        self.gercek("otomatik")
        self.ig.yorum("ornek.bir", "OTODM")
        self.tur(2)
        self.ig.cevap("ornek.bir")
        no = self.ig.kisi_no("ornek.bir")
        self.ig.sohbetler[no][0]["message"] = "istemiyorum, yazma"
        self.tur(3, ara=130)
        self.assertEqual(len(self.giden("ikinci")), 0)

    def test_durdurulmusken_yazilanlar_otomatige_gecince(self):
        """Durdur'dayken gelen yorumlar, sonra Otomatik seçilince kimseye sorulmadan gidiyor mu?"""
        self.gercek("otomatik")
        self.motor.kip_sec("durduruldu")
        self.ig.yorum("ornek.iki", "OTODM")
        self.saat.ileri(3 * GUN)
        self.motor.kip_sec("otomatik")
        self.tur(2)
        self.assertEqual(len(self.giden("ilk")), 0)

    def test_gercek_hizda_aralik_ve_saatlik_sinir(self):
        self.gercek("otomatik")
        for i in range(16):
            self.ig.yorum(f"ornek.{i}", "OTODM")
        anlar, onceki = [], 0
        for _ in range(500):  # 10 saniyelik adımlarla ~83 dakika
            self.saat.ileri(10)
            self.motor.tur()
            if len(self.giden("ilk")) > onceki:
                onceki = len(self.giden("ilk"))
                anlar.append(self.saat.kayma)
        self.assertGreaterEqual(min(b - a for a, b in zip(anlar, anlar[1:])), 300)
        for a in anlar:
            self.assertLessEqual(sum(a <= b < a + 3600 for b in anlar), 12)
        alicilar = [g["alici"]["comment_id"] for g in self.giden("ilk")]
        self.assertEqual(len(alicilar), len(set(alicilar)))

    def test_kip_ve_deneme_kapanip_acilinca_korunur(self):
        self.gercek("otomatik")
        self.motor.deneme_sec(True)
        m = self.ac()
        self.assertEqual((m.kip, m.deneme), ("otomatik", True))

    def test_ikinci_mesaj_hatasi_yeniden_gonderilince_ilk_tekrarlanmaz(self):
        self.gercek("otomatik")
        self.ig.yorum("ornek.uc", "OTODM")
        self.tur(2)
        self.ig.cevap("ornek.uc")
        self.ig.hata("ikinci", "kisi")
        self.tur(2, ara=130)
        self.motor.onayla([self.kisi("ornek.uc")["id"]])
        self.tur(3, ara=130)
        self.assertEqual((len(self.giden("ilk")), len(self.giden("ikinci"))), (1, 2))


class SaatiGeriBilgisayar(MotorTesti):
    bagla = False

    def test_acilistan_onceki_yorum_islenmez(self):
        """Bilgisayarın saati 2 saat geriyse, araç açılmadan 1 saat önceki yorum yeni sanılıyor mu?"""
        gercek_saat = time.time
        self.ig.saat = gercek_saat
        self.ig.yorum("ornek.eski", "OTODM", an=gercek_saat() - 3600)

        class GeriSaat:
            time = staticmethod(lambda: gercek_saat() - 7200)

        with mock.patch("motor.instagram.time", GeriSaat):
            depo = Depo(self.klasor / "v2" / "o.sqlite3")
            self.addCleanup(depo.kapat)
            m = Motor(depo, EnvDosyasi(self.klasor / "e2"), kok=self.ig.kok, saat=GeriSaat.time, zaman_asimi=1)
            m.baglan(ANAHTAR)
            m.tara()
        self.assertEqual([k["kullanici"] for k in m.kisiler()], [])


class Metin(unittest.TestCase):
    def test_ilk_mesajda_baglanti(self):
        kacan = [m for m in ("bak: ornek.com", "https://a.b", "bit.ly/abc", "ornek.academy", "ornek.software",
                             "ornek.dev.tr", "ornek .com", "ornek[.]com", "wa.me/90500", "ornek.agency",
                             "ornek.net.tr", "t.me/ornek", "ornek.digital", "ornek.website")
                 if not A.baglanti_var(m)]
        self.assertEqual(kacan, [])

    def test_istemeyen_ya_da_soran_otomatik_gitmez(self):
        tam = [y for y in ("OTODM istemiyorum", "OTODM göndermeyin lütfen", "OTODM yazmayın", "OTODM nedir?",
                           "OTODM ❌", "OTODM 👎", "bana OTODM atma lütfen", "OTODM gönderme",
                           "OTODM yazan herkese gönder", "lütfen OTODM yazmayı bırak", "@arkadas OTODM",
                           "OTODM geldi mi", "OTODM geldi sağol", "OTODM almadım", "OTODM alma lütfen",
                           "OTODM bana da dm atar mısın", "OTODM mesaj at lütfen değil")
               if esles(y, "OTODM") == "tam"]
        # Son listedeki tek gerçek istek:
        self.assertEqual(tam, ["OTODM bana da dm atar mısın"])

    def test_isteyen_eslesir(self):
        kacan = [y for y in ("OTODM", "otodm", "Oto Dm", "OTODM!!!", "otodm 🙏🙏", "OTODM'yi gönderir misin",
                             "otodm atar mısın hocam", "ÖTÖDM", "o t o d m", "oto-dm lütfen", "OTODM istiyorum",
                             "ＯＴＯＤＭ", "Otodm lütfennn") if esles(y, "OTODM") != "tam"]
        self.assertEqual(kacan, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
