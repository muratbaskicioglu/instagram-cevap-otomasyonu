import contextlib
import io
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from motor.depo import Depo  # noqa: E402
from motor.isleyici import Motor  # noqa: E402
from motor.ortam import EnvDosyasi  # noqa: E402
from sahte_instagram import ANAHTAR, SahteInstagram  # noqa: E402


IKINCI = "Teşekkürler! Bağlantı: https://ornek.com/rehber"  # yer tutucu dururken deneme kapanmaz


class Saat:
    def __init__(self):
        self.kayma = 0.0

    def __call__(self):
        return time.time() + self.kayma

    def ileri(self, sn):
        self.kayma += sn


class MotorTesti(unittest.TestCase):
    """Gerçek HTTP, gerçek SQLite; yalnız Instagram ve saat sahte."""
    bagla = True
    anahtar = ANAHTAR

    def setUp(self):
        self.klasor = Path(tempfile.mkdtemp(prefix="otodm-test-"))
        self.addCleanup(shutil.rmtree, self.klasor, True)
        self.saat = Saat()
        self.ig = SahteInstagram(saat=self.saat).calistir()
        self.addCleanup(self.ig.server_close)
        self.addCleanup(self.ig.shutdown)
        self.cikti = io.StringIO()
        y = contextlib.redirect_stderr(self.cikti)
        y.__enter__()
        self.addCleanup(y.__exit__, None, None, None)
        self.motor = self.ac()
        if self.bagla:
            self.motor.baglan(self.anahtar)

    def ac(self, **ek):
        """Aracı (yeniden) açar."""
        depo = Depo(self.klasor / "veri" / "otodm.sqlite3")
        self.addCleanup(depo.kapat)
        return Motor(depo, EnvDosyasi(self.klasor / ".env"), kok=self.ig.kok, saat=self.saat,
                     zaman_asimi=0.4, **ek)

    def gercek(self, kip="onay"):
        self.motor.ayar_kaydet({"ikinci_mesaj": IKINCI})
        self.motor.deneme_sec(False)
        self.motor.kip_sec(kip)

    def tur(self, kez=1, ara=0):
        for _ in range(kez):
            self.saat.ileri(ara)
            self.motor.sonraki_tarama = 0
            self.motor.tur()

    def kisi(self, ad):
        return next((k for k in self.motor.kisiler() if k["kullanici"] == ad), None)

    def giden(self, uc=None):
        return [g for g in self.ig.giden if uc in (None, g["uc"])]
