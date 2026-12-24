"""SQLite deposu. Bütün gönderim adımları isteğin ÖNCESİNDE buraya yazılır."""
import json
import os
import sqlite3
import threading
from pathlib import Path

# CREATE ... IF NOT EXISTS: her açılışta yeniden koşması güvenlidir.
SEMA = """
CREATE TABLE IF NOT EXISTS ayar (ad TEXT PRIMARY KEY, deger TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS gorulen (yorum_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS gonderim (
  id INTEGER PRIMARY KEY, hesap TEXT NOT NULL, kisi INTEGER NOT NULL,
  zaman REAL NOT NULL, deneme INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS gonderim_zaman ON gonderim (hesap, deneme, zaman);
CREATE TABLE IF NOT EXISTS kisi (
  id INTEGER PRIMARY KEY,
  hesap TEXT NOT NULL,
  kisi_id TEXT, kullanici TEXT NOT NULL DEFAULT '',
  yorum_id TEXT NOT NULL UNIQUE, yorum TEXT NOT NULL, yorum_zamani REAL NOT NULL,
  gonderi TEXT NOT NULL DEFAULT '', gonderi_link TEXT NOT NULL DEFAULT '',
  eslesme TEXT NOT NULL,
  durum TEXT NOT NULL,
  onay TEXT,                 -- 'el' | 'oto'
  sira_zamani REAL,
  yorum_cevabi TEXT,
  yorum_adimi TEXT,          -- NULL | denendi | tamam | belirsiz | hata
  ilk_adimi TEXT,            -- aynı değerler; NULL dışında yeniden istek atılmaz
  ikinci_adimi TEXT,         -- ayrıca: istemedi | ayni (istek hiç atılmaz)
  alici_id TEXT,
  ilk_zaman REAL, cevap_zamani REAL, ikinci_zaman REAL, kontrol_zamani REAL,
  deneme INTEGER NOT NULL DEFAULT 0,
  hata TEXT);
CREATE INDEX IF NOT EXISTS kisi_durum ON kisi (hesap, durum);
CREATE INDEX IF NOT EXISTS kisi_kimlik ON kisi (hesap, kisi_id);
"""


class Depo:
    def __init__(self, yol):
        yol = Path(yol)
        if not yol.parent.exists():
            yol.parent.mkdir(parents=True)
            # Kişi adları burada: depo git'e hiç girmesin.
            (yol.parent / ".gitignore").write_text("*\n", encoding="utf-8")
            os.chmod(str(yol.parent), 0o700)
        self.kilit = threading.RLock()
        self.b = sqlite3.connect(str(yol), check_same_thread=False, isolation_level=None, timeout=10)
        self.b.row_factory = sqlite3.Row
        self.b.executescript(SEMA)

    def sorgu(self, sql, *p):
        with self.kilit:
            return [dict(s) for s in self.b.execute(sql, p).fetchall()]

    def tek(self, sql, *p):
        satirlar = self.sorgu(sql, *p)
        return satirlar[0] if satirlar else None

    def yaz(self, sql, *p):
        """Etkilenen satır sayısını döner; 1 dönmesi 'işi ben kaptım' demektir."""
        with self.kilit:
            return self.b.execute(sql, p).rowcount

    def al(self, ad, yoksa=None):
        s = self.tek("SELECT deger FROM ayar WHERE ad=?", ad)
        return json.loads(s["deger"]) if s else yoksa

    def koy(self, ad, deger):
        self.yaz("INSERT INTO ayar(ad,deger) VALUES(?,?) "
                 "ON CONFLICT(ad) DO UPDATE SET deger=excluded.deger",
                 ad, json.dumps(deger, ensure_ascii=False))

    def kapat(self):
        with self.kilit:
            self.b.close()
