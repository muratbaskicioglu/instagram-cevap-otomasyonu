import http.client
import json
import threading
import unittest

from ortak import IKINCI, MotorTesti
from motor.sunucu import Sunucu
from sahte_instagram import ANAHTAR


class SunucuTesti(MotorTesti):
    bagla = False

    def setUp(self):
        super().setUp()
        arayuz = self.klasor / "arayuz"
        arayuz.mkdir()
        (arayuz / "index.html").write_text("<p>ekran</p>", encoding="utf-8")
        (self.klasor / "gizli.html").write_text("gizli", encoding="utf-8")
        self.s = Sunucu(self.motor, 0, arayuz)
        self.port = self.s.server_address[1]
        threading.Thread(target=self.s.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)
        self.cevaplar = []

    def istek(self, yontem, yol, govde=None, **baslik):
        b = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        ham = govde if isinstance(govde, (bytes, type(None))) else json.dumps(govde).encode()
        b.request(yontem, yol, ham, {k.replace("_", "-"): v for k, v in baslik.items()})
        c = b.getresponse()
        metin = c.read().decode()
        b.close()
        self.cevaplar.append(metin)
        return c.status, (json.loads(metin) if "json" in c.getheader("Content-Type") else metin)

    def test_sozlesme(self):
        kod, d = self.istek("GET", "/api/durum")
        self.assertEqual((kod, d["bagli"], d["hesap"], d["son_hata"]), (200, False, None, None))
        self.assertEqual(set(d), {"bagli", "hesap", "kip", "deneme", "son_tarama", "sonraki_tarama", "sayac", "son_hata"})
        self.assertEqual(self.istek("POST", "/api/tara", {})[0], 409)
        self.assertEqual(self.istek("POST", "/api/baglan", {"anahtar": ANAHTAR}),
                         (200, {"bagli": True, "hesap": "ornek.hesap"}))
        self.ig.yorum("bir", "OTODM"), self.ig.yorum("iki", "OTODM")
        self.assertEqual(self.istek("POST", "/api/tara", {})[0], 200)
        k = self.istek("GET", "/api/kisiler")[1]["kisiler"]
        self.assertLessEqual({"id", "kullanici", "yorum", "yorum_zamani", "gonderi", "gonderi_link", "durum",
                              "yorum_cevabi", "ilk_mesaj_zamani", "ikinci_mesaj_zamani", "hata"}, set(k[0]))
        self.assertEqual(self.istek("POST", "/api/atla", {"id": k[0]["id"]})[0], 200)
        self.assertEqual(self.istek("POST", "/api/onayla", {"idler": [k[1]["id"]]})[1]["onaylanan"], 1)
        self.assertEqual(self.istek("POST", "/api/kip", {"kip": "otomatik"})[1]["kip"], "otomatik")
        kod, c = self.istek("POST", "/api/deneme", {"acik": False})  # yer tutucu duruyor
        self.assertEqual((kod, list(c)), (409, ["hata"]))
        self.assertEqual(self.istek("POST", "/api/ayarlar", {"ikinci_mesaj": IKINCI})[0], 200)
        self.assertEqual(self.istek("POST", "/api/deneme", {"acik": False})[1]["deneme"], False)
        self.assertNotIn(ANAHTAR, "".join(self.cevaplar))

    def test_ayarlar(self):
        ilk = self.istek("GET", "/api/ayarlar")[1]
        self.assertEqual(set(ilk), {"kelime", "yorum_cevaplari", "ilk_mesaj", "ikinci_mesaj", "aralik_sn", "saatlik_sinir"})
        for kotu in ({"ilk_mesaj": "Al: https://ornek.com"}, {"ilk_mesaj": "ornek.com"}, {"ilk_mesaj": ""},
                     {"ilk_mesaj": "ş" * 501}, {"aralik_sn": 60}, {"aralik_sn": "300"}, {"saatlik_sinir": 0},
                     {"kelime": "🔥"}, {"yorum_cevaplari": []}, {"yorum_cevaplari": "x"}):
            with self.subTest(kotu):
                kod, c = self.istek("POST", "/api/ayarlar", {"ikinci_mesaj": "değişmemeli", **kotu})
                self.assertEqual((kod, list(c)), (400, ["hata"]))
        self.assertEqual(self.istek("GET", "/api/ayarlar")[1], ilk)
        yeni = {**ilk, "kelime": "bot", "ikinci_mesaj": "https://ornek.com", "aralik_sn": 120}
        self.assertEqual(self.istek("POST", "/api/ayarlar", yeni), (200, yeni))

    def test_hatali_istekler(self):
        for yol, govde, kod in (("/api/onayla", {"idler": [99]}, 404), ("/api/onayla", {}, 400),
                                ("/api/onayla", {"idler": "tumu"}, 409), ("/api/atla", {"id": "x"}, 400),
                                ("/api/atla", {"id": 10**30}, 400), ("/api/kip", {"kip": "x"}, 400),
                                ("/api/kip", {"kip": []}, 400), ("/api/deneme", {"acik": "hayır"}, 400),
                                ("/api/baglan", {"anahtar": 5}, 400), ("/api/kip", b"{bozuk", 400),
                                ("/api/kip", b"[]", 400), ("/api/yok", {}, 404), ("/api/kip", b"x" * 70000, 413)):
            with self.subTest(yol=yol, kod=kod):
                gelen, c = self.istek("POST", yol, govde)
                self.assertEqual((gelen, list(c)), (kod, ["hata"]))
        self.assertTrue(self.istek("GET", "/api/durum")[1]["deneme"])

    def test_yabanci_kaynak_reddedilir(self):
        yerel = f"http://127.0.0.1:{self.port}"
        self.assertEqual(self.istek("GET", "/api/durum", Host="kotu.ornek.com")[0], 403)
        self.assertEqual(self.istek("GET", "/", Host="kotu.ornek.com")[0], 403)
        for kaynak in ("https://kotu.ornek.com", "null", "http://127.0.0.1:1"):
            self.assertEqual(self.istek("POST", "/api/deneme", {"acik": False}, Origin=kaynak)[0], 403)
        self.assertTrue(self.motor.deneme)
        self.assertEqual(self.istek("POST", "/api/kip", {"kip": "onay"}, Origin=yerel)[0], 200)
        self.assertEqual(self.istek("GET", "/api/durum", Host=f"localhost:{self.port}")[0], 200)

    def test_arayuz_dosyalari(self):
        self.assertEqual(self.istek("GET", "/?ornek=1"), (200, "<p>ekran</p>"))
        for yol in ("/../gizli.html", "/%2e%2e/gizli.html", "/..%2fgizli.html", "/yok.js", "/%00", "/../.env"):
            self.assertEqual(self.istek("GET", yol)[0], 404, yol)


if __name__ == "__main__":
    unittest.main()
