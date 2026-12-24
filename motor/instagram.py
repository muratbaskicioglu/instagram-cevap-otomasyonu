"""Instagram Graph API istemcisi. Hata türü, isteğin gidip gitmediğini de söyler."""
import http.client
import json
import re
import ssl
import sys
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

from .ortam import gunluk

# Anahtar yalnız bu iki resmi adrese gider; hangisine gideceğini anahtarın türü belirler.
INSTAGRAM_KOK = "https://graph.instagram.com/v27.0"   # Instagram login ("IG..." anahtarı)
UNIFIED_KOK = "https://graph.facebook.com/v27.0"      # Unified login

ORAN_KODLARI = {4, 17, 32, 341, 613, 80001, 80002, 80006}
ANAHTAR_KODLARI = {102, 190}


class InstagramHatasi(Exception):
    """tur: oran | izin | anahtar -> gönderim durur · kisi -> yalnız bu kişi
    gitmedi -> istek hiç çıkmadı · belirsiz -> çıktı, sonucu bilinmiyor · gecici -> okuma sorunu"""

    def __init__(self, tur, mesaj):
        super().__init__(mesaj)
        self.tur = tur
        self.mesaj = mesaj


def _tls():
    ctx = ssl.create_default_context()
    # python.org'un Mac paketi sertifikasız gelir; sistemin kendi listesi yeter.
    if sys.platform == "darwin" and not ctx.cert_store_stats().get("x509_ca"):
        if Path("/etc/ssl/cert.pem").exists():
            ctx.load_verify_locations("/etc/ssl/cert.pem")
    return ctx


def _anahtar_mesaji(alt):
    if alt == 463:
        return "Instagram anahtarının süresi dolmuş. Meta panelinden yeni anahtar üretip yeniden bağla."
    if alt:
        return ("Instagram anahtarı artık geçerli değil; iptal edilmiş ya da hesabın bağlantısı değişmiş. "
                "Meta panelinden yeni anahtar üretip yeniden bağla.")
    return ("Instagram bu anahtarı okuyamadı. Eksik kopyalanmış ya da başka tür bir kod yapıştırılmış olabilir. "
            "Meta panelinde Generate token ile çıkan anahtarın tamamını yapıştır.")


def hata_coz(durum, govde, yazma):
    h = govde.get("error") if isinstance(govde, dict) else None
    h = h if isinstance(h, dict) else {}
    kod, alt = h.get("code"), h.get("error_subcode")
    kod = kod if isinstance(kod, int) else 0
    if kod == 368:
        return InstagramHatasi("oran", "Instagram bu hesabın işlemlerini geçici olarak kısıtladı. "
                               "Gönderim durdu; birkaç saat bekleyip yeniden başlat.")
    if durum == 429 or kod in ORAN_KODLARI:
        return InstagramHatasi("oran", "Instagram istek sınırına ulaşıldı. Gönderim durdu; "
                               "en az bir saat bekleyip yeniden başlat.")
    if durum == 401 or kod in ANAHTAR_KODLARI:
        return InstagramHatasi("anahtar", _anahtar_mesaji(alt))
    if alt in (2534022, 2018278):
        return InstagramHatasi("kisi", "24 saatlik mesaj süresi dolmuş, Instagram mesajı kabul etmedi.")
    if kod == 551 or alt == 1545041:
        return InstagramHatasi("kisi", "Bu kişi şu anda mesaj alamıyor.")
    if kod == 10900:
        return InstagramHatasi("kisi", "Bu yoruma daha önce özel mesaj gönderilmiş.")
    if durum == 403 or kod in (3, 10) or 200 <= kod <= 299:
        return InstagramHatasi("izin", "Instagram izin vermedi. Meta panelinde yorum ve mesaj "
                               "izinlerinin açık olduğunu kontrol edip yeniden bağla.")
    if durum >= 500 or durum < 400 or kod in (1, 2) or h.get("is_transient"):
        return InstagramHatasi("belirsiz" if yazma else "gecici",
                               "Instagram şu anda düzgün cevap vermiyor.")
    if kod == 100 and alt == 33:
        return InstagramHatasi("kisi", "Yorum silinmiş ya da artık erişilemiyor.")
    return InstagramHatasi("kisi", f"Instagram isteği kabul etmedi (hata kodu {kod or durum}).")


class Instagram:
    def __init__(self, anahtar, kok=None, zaman_asimi=20):
        """kok yalnız testte verilir (bu bilgisayardaki sahte sunucu)."""
        self.unified = not anahtar.startswith("IG")
        p = urlsplit((kok or (UNIFIED_KOK if self.unified else INSTAGRAM_KOK)).rstrip("/"))
        self.yerel = p.hostname in ("127.0.0.1", "localhost")
        # Yanlış yazılmış bir adres anahtarı yabancıya götürmesin.
        if kok and not (self.yerel and p.scheme in ("http", "https")):
            raise ValueError("API adresi yalnız bu bilgisayar olabilir; resmi adresi araç kendisi seçer.")
        self._p, self._anahtar, self._zaman_asimi = p, anahtar, zaman_asimi
        self.saat_farki = 0.0

    def _istek(self, yontem, yol, sorgu=None, form=None, veri=None, surumlu=True, basliksiz=False):
        yazma = yontem == "POST"
        kok = self._p.path if surumlu else re.sub(r"/v\d+(\.\d+)?$", "", self._p.path)
        adres = kok + yol + ("?" + urlencode(sorgu) if sorgu else "")
        basliklar = {"Accept": "application/json", "User-Agent": "otodm/1.0"}
        if not basliksiz:
            basliklar["Authorization"] = "Bearer " + self._anahtar
        govde = None
        if form is not None:
            govde = urlencode(form).encode()
            basliklar["Content-Type"] = "application/x-www-form-urlencoded"
        elif veri is not None:
            govde = json.dumps(veri, ensure_ascii=False).encode("utf-8")
            basliklar["Content-Type"] = "application/json"

        if self._p.scheme == "https":
            bag = http.client.HTTPSConnection(self._p.netloc, timeout=self._zaman_asimi, context=_tls())
        else:
            bag = http.client.HTTPConnection(self._p.netloc, timeout=self._zaman_asimi)
        try:
            try:
                bag.connect()
            except OSError:
                # Bağlantı kurulmadan hiçbir şey gitmemiştir: yeniden denemek güvenli.
                raise InstagramHatasi("gitmedi" if yazma else "gecici",
                                      "Instagram'a bağlanılamadı. İnternetini kontrol et; "
                                      "araç kendisi yeniden deneyecek.") from None
            try:
                bag.request(yontem, adres, body=govde, headers=basliklar)
                cevap = bag.getresponse()
                ham = cevap.read()
            except (OSError, http.client.HTTPException):
                raise InstagramHatasi("belirsiz" if yazma else "gecici",
                                      "Instagram zamanında cevap vermedi.") from None
        finally:
            bag.close()
        self._saati_ayarla(cevap.getheader("Date"))
        try:
            sonuc = json.loads(ham.decode("utf-8"))
        except ValueError:
            sonuc = None
        if cevap.status != 200 or not isinstance(sonuc, dict) or "error" in sonuc:
            h = sonuc.get("error") if isinstance(sonuc, dict) else None
            kod, alt = (h.get("code"), h.get("error_subcode")) if isinstance(h, dict) else (None, None)
            # Meta'nın hata metninde anahtar geçebilir: günlüğe yalnız sayılar yazılır.
            gunluk("Meta hatası: HTTP %d, kod %s, alt kod %s." % (
                cevap.status, *(n if isinstance(n, int) else "yok" for n in (kod, alt))))
            raise hata_coz(cevap.status, sonuc, yazma)
        return sonuc

    def _saati_ayarla(self, tarih):
        """Bilgisayarın saati yanlışsa yorum zamanlarını Instagram'ın saatiyle karşılaştırırız."""
        try:
            fark = parsedate_to_datetime(tarih).timestamp() - time.time()
        except (TypeError, ValueError):
            return
        self.saat_farki = fark if abs(fark) > 5 else 0.0

    # --- okuma ---
    def ben(self):
        return self._unified_hesap() if self.unified else self._instagram_hesap()

    def _unified_hesap(self):
        """Bu türde /me sistem kullanıcısını döner; hesap ayrı listeden okunur."""
        try:
            s = self._istek("GET", "/me/assigned_instagram_accounts", {"fields": "id,username"})
        except InstagramHatasi as e:
            if e.tur != "kisi":
                raise
            raise InstagramHatasi("izin", "Bu anahtarla Instagram hesabına ulaşılamadı. Başka tür bir anahtar "
                                  "olabilir; Meta panelinde API setup with Unified login bölümünden al.") from None
        hesaplar = s.get("data") or []
        if not hesaplar:
            raise InstagramHatasi("izin", "Anahtar çalışıyor ama ona bağlı Instagram hesabı yok. Meta panelinde "
                                  "anahtarı alırken hesabını seç. Yine olmazsa KURULUM.md dosyasındaki "
                                  "Takılırsan bölümüne bak.")
        if len(hesaplar) > 1:
            raise InstagramHatasi("izin", f"Bu anahtar {len(hesaplar)} Instagram hesabına bağlı; araç hangisini "
                                  "kullanacağını tahmin etmez. Meta panelinde yalnız tek hesap seçerek "
                                  "yeni anahtar al.")
        h = hesaplar[0]
        if not h.get("id") or not h.get("username"):
            raise InstagramHatasi("izin", "Instagram hesap bilgisini vermedi. Anahtarın instagram_basic iznini "
                                  "kontrol edip yeniden bağla.")
        return {"id": str(h["id"]), "uygulama_id": "", "ad": h["username"]}

    def _instagram_hesap(self):
        s = self._istek("GET", "/me", {"fields": "user_id,username"})
        if isinstance(s.get("data"), list) and s["data"]:
            s = s["data"][0]  # belge liste gösteriyor, uç düz nesne dönebiliyor
        kimlik = s.get("user_id") or s.get("id")
        if not kimlik or not s.get("username"):
            raise InstagramHatasi("izin", "Instagram hesap bilgisini vermedi. Hesabın işletme ya da "
                                  "içerik üreticisi hesabı olduğunu kontrol et.")
        return {"id": str(kimlik), "uygulama_id": str(s.get("id") or ""), "ad": s["username"]}

    def gonderiler(self, hesap_id, adet=500):
        """Yeniden eskiye bütün gönderiler; eski bir gönderiye yazan da kaçmasın."""
        hepsi, imlec = [], None
        while len(hepsi) < adet:
            sorgu = {"fields": "id,caption,permalink,timestamp,comments_count", "limit": 50}
            if imlec:
                sorgu["after"] = imlec
            s = self._istek("GET", f"/{quote(hesap_id)}/media", sorgu)
            hepsi += s.get("data") or []
            sayfa = s.get("paging") or {}
            imlec = (sayfa.get("cursors") or {}).get("after") if sayfa.get("next") else None
            if not imlec:
                break
        return hepsi[:adet]

    def yorumlar(self, gonderi_id, sonrasi=None):
        sorgu = {"fields": "id,text,timestamp,username,from", "limit": 50}
        if sonrasi:
            sorgu["after"] = sonrasi
        s = self._istek("GET", f"/{quote(gonderi_id)}/comments", sorgu)
        sayfa = s.get("paging") or {}
        # paging.next anahtarı adresin içinde taşır; yalnız imleci kullanırız.
        imlec = (sayfa.get("cursors") or {}).get("after") if sayfa.get("next") else None
        return s.get("data") or [], imlec

    def kisinin_mesajlari(self, hesap_id, alici_id):
        """Kişinin bize yazdığı mesajlar: (ISO zaman, metin). Metin saklanmaz, yalnız ret için bakılır."""
        kim = quote(hesap_id) if self.unified else "me"
        s = self._istek("GET", f"/{kim}/conversations", {"platform": "instagram", "user_id": alici_id})
        mesajlar = []
        for sohbet in (s.get("data") or [])[:1]:
            m = self._istek("GET", f"/{quote(str(sohbet['id']))}",
                            {"fields": "messages{id,created_time,from,message}"})
            for mesaj in ((m.get("messages") or {}).get("data") or [])[:20]:
                if not mesaj.get("from"):
                    mesaj = self._istek("GET", f"/{quote(str(mesaj['id']))}",
                                        {"fields": "id,created_time,from,message"})
                if str((mesaj.get("from") or {}).get("id")) == str(alici_id):
                    mesajlar.append((mesaj.get("created_time"), mesaj.get("message") or ""))
        return mesajlar

    def anahtar_yenile(self):
        """Yalnız Instagram login anahtarı böyle yenilenir."""
        s = self._istek("GET", "/refresh_access_token",
                        {"grant_type": "ig_refresh_token", "access_token": self._anahtar},
                        surumlu=False, basliksiz=True)
        return s.get("access_token")

    # --- yazma: yalnız Motor._kapidan çağırır ---
    def yoruma_cevap(self, yorum_id, metin):
        return self._istek("POST", f"/{quote(yorum_id)}/replies", form={"message": metin})

    def ilk_mesaj(self, hesap_id, yorum_id, metin):
        return self._istek("POST", f"/{quote(hesap_id)}/messages",
                           veri={"recipient": {"comment_id": yorum_id}, "message": {"text": metin}})

    def ikinci_mesaj(self, hesap_id, alici_id, metin):
        return self._istek("POST", f"/{quote(hesap_id)}/messages",
                           veri={"recipient": {"id": alici_id}, "message": {"text": metin}})
