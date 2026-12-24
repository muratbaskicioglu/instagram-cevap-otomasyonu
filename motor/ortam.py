"""Klasör yolları, .env dosyası, zaman biçimi ve günlük."""
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
ANAHTAR_ADI = "INSTAGRAM_ANAHTARI"  # .env.ornek ile aynı ad


def veri_koku():
    """.env ve veri/ burada durur. Testler OTODM_KLASOR ile başka yere çevirir."""
    return Path(os.environ.get("OTODM_KLASOR") or PROJE)


class EnvDosyasi:
    def __init__(self, yol):
        self.yol = Path(yol)

    def _satirlar(self):
        try:
            return self.yol.read_text(encoding="utf-8-sig").splitlines()
        except FileNotFoundError:
            return []

    def oku(self, ad):
        for satir in self._satirlar():
            sol, esit, sag = satir.partition("=")
            if esit and sol.strip() == ad:
                return sag.strip().strip("\"'")
        return ""

    def yaz(self, ad, deger):
        """Öteki satırları korur; dosya hiçbir an başkasına açık ya da yarım kalmaz."""
        satirlar, yazildi = [], False
        for satir in self._satirlar():
            sol, esit, _ = satir.partition("=")
            if esit and sol.strip() == ad:
                if not yazildi:
                    satirlar.append(f"{ad}={deger}")
                    yazildi = True
            else:
                satirlar.append(satir)
        if not yazildi:
            satirlar.append(f"{ad}={deger}")
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        gecici = self.yol.with_name(self.yol.name + ".gecici")
        if gecici.exists():
            gecici.unlink()
        fd = os.open(str(gecici), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(satirlar) + "\n")
        os.replace(str(gecici), str(self.yol))

    def izni_daralt(self):
        if self.yol.exists():
            os.chmod(str(self.yol), 0o600)


def iso(sn):
    if sn is None:
        return None
    return datetime.fromtimestamp(sn, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def zaman_oku(metin):
    """Instagram '2026-12-24T18:43:55+0000' yazar; Python 3.9 bunu kendisi okuyamaz."""
    if not metin:
        return None
    duz = re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", str(metin).strip().replace("Z", "+00:00"))
    try:
        an = datetime.fromisoformat(duz)
    except ValueError:
        return None
    if an.tzinfo is None:
        an = an.replace(tzinfo=timezone.utc)
    return an.timestamp()


def gunluk(mesaj):
    """Ekran canlı yayında olabilir: buraya kişi adı, mesaj metni ya da anahtar YAZILMAZ."""
    print(f"{datetime.now():%H:%M:%S}  {mesaj}", file=sys.stderr, flush=True)
