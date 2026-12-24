"""Sahte Instagram: graph.instagram.com ve graph.facebook.com (Unified login) uçlarımızı belgedeki biçimle taklit eder.

Tek başına: python3 testler/sahte_instagram.py 8871
  OTODM_API_KOK=http://127.0.0.1:8871/v27.0 OTODM_KLASOR=<geçici klasör> python3 otodm.py
  Anahtar: IGSAHTE-ANAHTAR-123456 (Instagram login) · EAASAHTE-ANAHTAR-123456 (Unified login)
  Unified hesap listesi: POST /_hesaplar {"adet":0|1|2}
  Yorum ekle:  POST /_yorum  {"ad":"ornek.kisi","metin":"OTODM"}
  Cevap yazdır: POST /_cevap {"ad":"ornek.kisi"}
  Hata kur:    POST /_hata   {"uc":"hesap|replies|ilk|ikinci|comments|media|conversations","tur":"oran|izin|anahtar|suresi|iptal|kisi|asim|500","kez":1}
  Giden istekler: GET /_giden
"""
import json
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

ANAHTAR = "IGSAHTE-ANAHTAR-123456"
UNIFIED = "EAASAHTE-ANAHTAR-123456"
HESAP = "17841400000000001"
HATALAR = {
    "oran": (400, {"message": "Application request limit reached", "type": "OAuthException", "code": 4}),
    "izin": (403, {"message": "Permission denied", "type": "OAuthException", "code": 10}),
    "anahtar": (400, {"message": "Error validating access token", "type": "OAuthException", "code": 190}),
    "suresi": (400, {"message": "Session has expired", "type": "OAuthException", "code": 190, "error_subcode": 463}),
    "iptal": (400, {"message": "The session is invalid", "type": "OAuthException", "code": 190, "error_subcode": 467}),
    "kisi": (400, {"message": "Unsupported request", "type": "IGApiException", "code": 100}),
    "kisit": (400, {"message": "Temporarily blocked", "type": "OAuthException", "code": 368}),
    "500": (500, {"message": "Unknown error", "type": "OAuthException", "code": 2}),
}


def ig_zaman(sn):
    return datetime.fromtimestamp(sn, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")


class SahteInstagram(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=0, saat=time.time):
        super().__init__(("127.0.0.1", port), _Uc)
        self.saat = saat
        self.kilit = threading.RLock()
        self.anahtarlar = {ANAHTAR, UNIFIED}
        self.hesaplar = [{"id": HESAP, "username": "ornek.hesap"}]
        self.kok = f"http://127.0.0.1:{self.server_address[1]}/v27.0"
        self.gonderiler = [{"id": "m1", "caption": "Örnek video", "timestamp": ig_zaman(saat() - 86400),
                            "permalink": "https://www.instagram.com/p/ornek/"}]
        self.yorumlar, self.kisiler, self.sohbetler = [], {}, {}
        self.giden, self.okunan, self.hatalar, self.sayac = [], [], [], 0
        self.yorum_okunan = []  # yorumları istenen gönderiler

    def calistir(self):
        threading.Thread(target=self.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        return self

    def handle_error(self, *_):
        pass

    def yeni(self, on):
        self.sayac += 1
        return f"{on}{self.sayac}"

    def kisi_no(self, ad):
        return self.kisiler.setdefault(ad, f"igsid-{len(self.kisiler) + 1}")

    def yorum(self, ad, metin, an=None, gonderi="m1", kimlik=None, kimliksiz=False):
        with self.kilit:
            y = {"id": self.yeni("c"), "text": metin, "timestamp": ig_zaman(an or self.saat()), "_g": gonderi}
            if not kimliksiz:
                y.update(username=ad, **{"from": {"id": kimlik or self.kisi_no(ad), "username": ad}})
            self.yorumlar.insert(0, y)
            return y["id"]

    def cevap(self, ad, an=None):
        """Kişi özel mesaja cevap yazar."""
        with self.kilit:
            no = self.kisi_no(ad)
            self.sohbetler.setdefault(no, []).insert(
                0, {"id": self.yeni("mes"), "created_time": ig_zaman(an or self.saat()),
                    "from": {"id": no, "username": ad}, "message": "evet"})

    def hata(self, uc, tur, kez=1):
        self.hatalar.append([uc, tur, kez])

    def _hata_al(self, uc):
        for h in self.hatalar:
            if h[0] == uc and h[2] > 0:
                h[2] -= 1
                return h[1]
        return None


class _Uc(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def _yaz(self, kod, veri):
        ham = json.dumps(veri).encode()
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=UTF-8")
        self.send_header("Content-Length", str(len(ham)))
        self.end_headers()
        self.wfile.write(ham)

    def _red(self, tur):
        kod, h = HATALAR[tur]
        # Gerçek Meta metninde anahtar geçebilir; araç bunu hiçbir yere yazmamalı.
        h = {**h, "message": h["message"] + " " + (self.headers.get("Authorization") or "")}
        self._yaz(kod, {"error": {**h, "fbtrace_id": "Asahte"}})

    def _kurulu_hata(self, uc):
        tur = self.server._hata_al(uc)
        if tur == "asim":
            time.sleep(1.2)  # istek ULAŞTI, cevap gecikti: tekrar gönderilirse çift mesaj olur
            self.close_connection = True
            return True
        if tur:
            self._red(tur)
            return True
        return False

    def _yetki(self, sorgu):
        verilen = (self.headers.get("Authorization") or "").replace("Bearer ", "") or sorgu.get("access_token", "")
        self.unified = not verilen.startswith("IG")
        if verilen in self.server.anahtarlar:
            return True
        self._red("anahtar")
        return False

    def do_GET(self):
        s, u = self.server, urlsplit(self.path)
        sorgu = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/_giden":
            return self._yaz(200, {"giden": s.giden})
        if not self._yetki(sorgu):
            return None
        with s.kilit:
            s.okunan.append(u.path)
        if u.path == "/refresh_access_token" and not self.unified:
            yeni = "IGSAHTE-YENI-ANAHTAR-9"
            s.anahtarlar.add(yeni)
            return self._yaz(200, {"access_token": yeni, "token_type": "bearer", "expires_in": 5183944})
        p = u.path.split("/")[2:]  # /v27.0/...
        if p == ["me"] and self.unified:
            return self._yaz(200, {"id": "122000000000001", "name": "Ornek Sistem Kullanicisi"})
        if p == ["me", "assigned_instagram_accounts"] and self.unified:
            return self._kurulu_hata("hesap") or self._yaz(200, {"data": s.hesaplar})
        if p == ["me"]:
            return self._yaz(200, {"user_id": HESAP, "username": "ornek.hesap", "id": "9000001"})
        if p[-1] == "media" and p[0] == HESAP:
            if self._kurulu_hata("media"):
                return None
            bas, boy = int(sorgu.get("after", 0)), int(sorgu["limit"])
            veri = {"data": [{**g, "comments_count": sum(y["_g"] == g["id"] for y in s.yorumlar)}
                             for g in s.gonderiler[bas:bas + boy]]}
            if bas + boy < len(s.gonderiler):
                veri["paging"] = {"cursors": {"after": str(bas + boy)},
                                  "next": "https://graph.instagram.com/gizli?access_token=gizli"}
            return self._yaz(200, veri)
        if p[-1] == "comments":
            s.yorum_okunan.append(p[0])
            if self._kurulu_hata("comments"):
                return None
            hepsi = [{k: v for k, v in y.items() if k != "_g"} for y in s.yorumlar if y["_g"] == p[0]]
            bas, boy = int(sorgu.get("after", 0)), min(int(sorgu.get("limit", 25)), 50)
            veri = {"data": hepsi[bas:bas + boy]}
            if hepsi:
                veri["paging"] = {"cursors": {"before": str(bas), "after": str(bas + boy)}}
                if bas + boy < len(hepsi):
                    veri["paging"]["next"] = "https://graph.instagram.com/gizli?access_token=gizli"
            return self._yaz(200, veri)
        if p == [HESAP if self.unified else "me", "conversations"]:
            if self._kurulu_hata("conversations"):
                return None
            no = sorgu["user_id"]
            return self._yaz(200, {"data": [{"id": "s-" + no, "updated_time": ig_zaman(s.saat())}]
                                   if no in s.sohbetler else []})
        if p[0].startswith("s-"):
            return self._yaz(200, {"id": p[0], "messages": {"data": s.sohbetler[p[0][2:]]}})
        return self._red("kisi")

    def do_POST(self):
        s, u = self.server, urlsplit(self.path)
        ham = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        if u.path.startswith("/_"):
            g = json.loads(ham or "{}")
            if u.path == "/_yorum":
                return self._yaz(200, {"id": s.yorum(g["ad"], g["metin"], kimliksiz=g.get("kimliksiz", False))})
            if u.path == "/_cevap":
                s.cevap(g["ad"])
            elif u.path == "/_hesaplar":
                s.hesaplar = [{"id": str(int(HESAP) + i), "username": "ornek.hesap" + "2" * i} for i in range(g["adet"])]
            elif u.path == "/_hata":
                s.hata(g["uc"], g["tur"], g.get("kez", 1))
            return self._yaz(200, {})
        if not self._yetki({}):
            return None
        p = u.path.split("/")[2:]
        json_mu = self.headers.get("Content-Type", "").startswith("application/json")
        govde = json.loads(ham) if json_mu else {k: v[0] for k, v in parse_qs(ham).items()}
        with s.kilit:
            if p[-1] == "replies":
                s.giden.append({"uc": "replies", "yorum": p[0], "metin": govde["message"]})
                if self._kurulu_hata("replies"):
                    return None
                return self._yaz(200, {"id": s.yeni("r")})
            if p == [HESAP, "messages"]:
                alici, metin = govde["recipient"], govde["message"]["text"]
                uc = "ilk" if "comment_id" in alici else "ikinci"
                s.giden.append({"uc": uc, "alici": alici, "metin": metin})
                if self._kurulu_hata(uc):
                    return None
                if uc == "ilk":
                    y = next(y for y in s.yorumlar if y["id"] == alici["comment_id"])
                    no = (y.get("from") or {}).get("id", "igsid-bilinmeyen")
                    s.sohbetler.setdefault(no, []).insert(
                        0, {"id": s.yeni("mes"), "created_time": ig_zaman(s.saat()),
                            "from": {"id": HESAP, "username": "ornek.hesap"}, "message": metin})
                else:
                    no = alici["id"]
                return self._yaz(200, {"recipient_id": no, "message_id": s.yeni("mid")})
        return self._red("kisi")


if __name__ == "__main__":
    sunucu = SahteInstagram(int(sys.argv[1]) if len(sys.argv) > 1 else 8871)
    print("Sahte Instagram:", sunucu.kok, flush=True)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
