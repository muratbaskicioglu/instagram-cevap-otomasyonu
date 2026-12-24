"""Yerel sunucu: API ve arayuz/ dosyaları. Yalnız bu bilgisayardan erişilir."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .isleyici import IstekHatasi
from .ortam import PROJE, gunluk

# Windows kayıt defteri .js türünü bozabildiği için tür listesi burada.
TURLER = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
          ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
          ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp",
          ".ico": "image/x-icon", ".woff2": "font/woff2"}
EN_COK_GOVDE = 64 * 1024


class Sunucu(ThreadingHTTPServer):
    daemon_threads = True
    # Windows'ta bu açık kalırsa iki kopya aynı kapıyı dinleyebilir.
    allow_reuse_address = os.name != "nt"

    def __init__(self, motor, port=8870, arayuz=None):
        self.motor = motor
        self.arayuz = Path(arayuz or PROJE / "arayuz").resolve()
        super().__init__(("127.0.0.1", port), Istek)
        p = self.server_address[1]
        self.adresler = {f"127.0.0.1:{p}", f"localhost:{p}"}

    def handle_error(self, request, client_address):
        pass  # tarayıcı sekmeyi kapatınca düşen bağlantı; varsayılanı ekrana iz basar


class Istek(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "otodm", ""
    timeout = 30

    def log_message(self, *_):
        pass

    def do_GET(self):
        self._karsila("GET")

    def do_HEAD(self):
        self._karsila("GET")

    def do_POST(self):
        self._karsila("POST")

    def _karsila(self, yontem):
        try:
            govde = self._govde() if yontem == "POST" else {}
            self._kapi_kontrol()
            yol = unquote(urlsplit(self.path).path)
            if yol.startswith("/api/"):
                self._json(200, self._api(yontem, yol[5:], govde))
            elif yontem == "GET":
                self._dosya(yol)
            else:
                raise IstekHatasi("Böyle bir adres yok.", 404)
        except IstekHatasi as e:
            self._json(e.kod, {"hata": e.mesaj})
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception as e:
            gunluk(f"İstek işlenemedi: {type(e).__name__}")
            self._json(500, {"hata": "Araçta beklenmeyen bir sorun oldu. Yeniden dene."})

    def _kapi_kontrol(self):
        izinli = self.server.adresler
        if (self.headers.get("Host") or "").lower() not in izinli:
            raise IstekHatasi("Bu araç yalnız bu bilgisayardan açılır.", 403)
        kaynak = self.headers.get("Origin")
        if kaynak is not None and kaynak.lower() not in {"http://" + a for a in izinli}:
            raise IstekHatasi("Başka bir siteden gelen istek kabul edilmez.", 403)

    def _govde(self):
        try:
            boy = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            boy = -1
        if not 0 <= boy <= EN_COK_GOVDE or self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            raise IstekHatasi("Gönderilen bilgi çok büyük ya da bozuk.", 413)
        ham = self.rfile.read(boy)
        try:
            veri = json.loads(ham.decode("utf-8")) if ham.strip() else {}
        except ValueError:
            veri = None
        if not isinstance(veri, dict):
            raise IstekHatasi("Gönderilen bilgi okunamadı.")
        return veri

    def _api(self, yontem, ad, g):
        m = self.server.motor
        if yontem == "GET":
            if ad == "durum":
                return m.durum()
            if ad == "kisiler":
                return {"kisiler": m.kisiler()}
            if ad == "ayarlar":
                return m.ayarlar()
        else:
            if ad == "ayarlar":
                return m.ayar_kaydet(g)
            if ad == "baglan":
                return m.baglan(g.get("anahtar"))
            if ad == "tara":
                if not m.bagli:
                    raise IstekHatasi("Önce Instagram hesabını bağla.", 409)
                # Uzun sürerse ekranı bekletme; tarama arkada biter.
                t = threading.Thread(target=self._tara, daemon=True)
                t.start()
                t.join(20)
                return m.durum()
            if ad == "onayla":
                return {**m.onayla(g.get("idler")), **m.durum()}
            if ad == "atla":
                m.atla(g.get("id"))
                return m.durum()
            if ad == "kip":
                m.kip_sec(g.get("kip"))
                return m.durum()
            if ad == "deneme":
                m.deneme_sec(g.get("acik"))
                return m.durum()
        raise IstekHatasi("Böyle bir adres yok.", 404)

    def _tara(self):
        try:
            self.server.motor.tara()
        except IstekHatasi:
            pass
        except Exception as e:
            gunluk(f"Tarama yarıda kaldı: {type(e).__name__}")

    def _dosya(self, yol):
        kok = self.server.arayuz
        try:
            dosya = (kok / (yol.lstrip("/") or "index.html")).resolve()
            dosya.relative_to(kok)
            tur = TURLER[dosya.suffix.lower()]
            icerik = dosya.read_bytes()
        except (ValueError, KeyError, OSError):
            raise IstekHatasi("Sayfa bulunamadı.", 404) from None
        self._yaz(200, tur, icerik)

    def _json(self, kod, veri):
        self._yaz(kod, TURLER[".json"], json.dumps(veri, ensure_ascii=False).encode("utf-8"))

    def _yaz(self, kod, tur, icerik):
        try:
            self.send_response(kod)
            for ad, deger in (("Content-Type", tur), ("Content-Length", str(len(icerik))),
                              ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                              ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer")):
                self.send_header(ad, deger)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(icerik)
        except (ConnectionError, TimeoutError):
            self.close_connection = True
