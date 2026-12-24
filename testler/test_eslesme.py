import unittest

import ortak  # noqa: F401
from motor.ayarlar import baglanti_var
from motor.eslesme import esles, istemiyor


class Eslesme(unittest.TestCase):
    def dene(self, beklenen, yorumlar, kelime="OTODM"):
        for y in yorumlar:
            with self.subTest(y):
                self.assertEqual(esles(y, kelime), beklenen)

    def test_tam(self):
        self.dene("tam", ["OTODM", "otodm", "OtoDm!!!", "🔥 otodm 🔥", "oto dm", "oto-dm", "OTO DM.", "#otodm",
                          "O T O D M", "otodm otodm", "Ötödm", "𝐎𝐓𝐎𝐃𝐌", "otodm istiyorum", "OTODM LÜTFEN",
                          "otodm lütfennn", "bana otodm gönder", "otodm atar mısın", "OTODM ATAR MISIN",
                          "hocam otodm yollar mısınız", "OTODM'yi gönderir misin 🙏", "oto dm istiyorum"])

    def test_gecer(self):
        self.dene("gecer", ["otodm nedir", "otodm istemiyorum", "otodm lütfen atma", "otodm yazdım gelmedi",
                            "otodm gönderme", "abi otodm", "@ornek.arkadas otodm", "otodmyi istiyorum",
                            "bence otodm çalışmıyor lütfen düzelt", "otodmmm"])

    def test_olumsuz_simge_onaya_duser(self):
        self.dene("gecer", ["OTODM ❌", "👎🏽 otodm", "OTODM lütfen 🚫"])

    def test_istemiyor(self):
        for m in ["istemiyorum, yazma", "İSTEMİYORUM", "Hayır", "gönderme", "mesaj atmayın", "gerek yok", "yok",
                  "👎", "❌", "bana yazmayı bırak", "istemiyorummm"]:
            self.assertTrue(istemiyor(m), m)
        for m in ["evet", "Evet istiyorum", "", None, "yazmadım mı", "linki bırak", "sorun yok gönder", "neden gelmedi",
                  "göndermedin", "🔥", "atar mısın", "istemiyor musun"]:
            self.assertFalse(istemiyor(m), m)

    def test_yok(self):
        self.dene(None, ["", None, "harika video", "foto dm", "oto", "dm at", "@otodm", "🔥"])

    def test_turkce_kelime(self):
        self.dene("tam", ["BİLGİ", "bilgi", "BILGI", "bılgı lütfen"], "Bilgi")
        self.dene(None, ["robot", "bo tamam"], "BOT")

    def test_baglanti(self):
        for m in ["https://ornek.com", "www.ornek.com", "ornek.com/x", "bak: Ornek.COM.TR", "t.me/ornek", "bit.ly/a",
                  "ornek.dev", "ornek.academy", "ornek.digital", "ornek .com", "ornek[.]com"]:
            self.assertTrue(baglanti_var(m), m)
        for m in ["Selam! OTODM yazdın.", "Bitti.Tamam", "3.5 dakika", "vb. şeyler", 'Bana "evet" yaz...', "Selam .Come", "Bitti (bak) tamam"]:
            self.assertFalse(baglanti_var(m), m)


if __name__ == "__main__":
    unittest.main()
