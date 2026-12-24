#!/usr/bin/env python3
"""Instagram cevap otomasyonu. Başlat: python3 otodm.py · Ekran: http://127.0.0.1:8870"""
import os
import signal
import sys
import threading

if sys.version_info < (3, 9):
    sys.exit("Python 3.9 ya da daha yenisi gerekli: https://www.python.org/downloads/")

from motor.depo import Depo
from motor.isleyici import Motor
from motor.ortam import EnvDosyasi, veri_koku
from motor.sunucu import Sunucu


def main():
    for akis in (sys.stdout, sys.stderr):
        if akis and hasattr(akis, "reconfigure"):
            akis.reconfigure(encoding="utf-8", errors="replace")  # eski Windows konsolu
    port = int(os.environ.get("OTODM_PORT") or 8870)
    api = os.environ.get("OTODM_API_KOK") or ""  # yalnız sahte sunucu için
    klasor = veri_koku()
    hiz = {}
    if api.startswith(("http://127.0.0.1:", "http://localhost:")):
        # Yalnız sahte sunucuyla: testte dakikalarca beklememek için. Gerçek Instagram'da yok sayılır.
        if os.environ.get("OTODM_TEST_TARAMA_SN"):
            hiz["tarama_sn"] = float(os.environ["OTODM_TEST_TARAMA_SN"])
        if os.environ.get("OTODM_TEST_ARALIK_SN"):
            hiz["aralik"] = float(os.environ["OTODM_TEST_ARALIK_SN"])
        if os.environ.get("OTODM_TEST_ZAMAN_ASIMI_SN"):
            hiz["zaman_asimi"] = float(os.environ["OTODM_TEST_ZAMAN_ASIMI_SN"])
    try:
        # Kapı depodan önce alınır: ikinci kopya, çalışan aracın yarım gönderimine dokunamaz.
        sunucu = Sunucu(None, port)
    except OSError:
        sys.exit(f"{port} numaralı kapı dolu. Araç zaten çalışıyor olabilir: http://127.0.0.1:{port}")

    motor = Motor(Depo(klasor / "veri" / "otodm.sqlite3"), EnvDosyasi(klasor / ".env"), kok=api, **hiz)
    sunucu.motor = motor

    def dur(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, dur)
    isci = threading.Thread(target=motor.calis, daemon=True)
    isci.start()
    print(f"Hazır: http://127.0.0.1:{port}  (durdurmak için Ctrl+C)", flush=True)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        print("\nKapanıyor…", flush=True)
    finally:
        motor.kapat()
        isci.join(5)
        sunucu.server_close()


if __name__ == "__main__":
    main()
