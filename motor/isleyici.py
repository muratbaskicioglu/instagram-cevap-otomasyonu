"""Motor: tarar, sıraya alır, gönderir.

Güvence: her gönderim adımı istekten ÖNCE 'denendi' diye yazılır. Araç o anda kapansa bile
açılışta 'belirsiz' olur ve yeniden gönderilmez.
"""
import hashlib
import re
import threading
import time

from . import ayarlar as A
from .eslesme import esles, istemiyor
from .instagram import Instagram, InstagramHatasi
from .ortam import ANAHTAR_ADI, gunluk, iso, zaman_oku

KIPLER = ("onay", "otomatik", "durduruldu")
TARAMA_SN = 120
GUN = 86400
BELIRSIZ = ("Belirsiz: Instagram zamanında cevap vermedi. Mesaj gitmiş olabilir, "
            "bu yüzden yeniden gönderilmedi.")
BAGLANTI_YOK = (f'İkinci mesajda "{A.YER_TUTUCU}" yazısı duruyor. Ayarlar\'ı aç, İkinci mesaj kutusunda '
                "o yazının yerine kendi bağlantını koyup kaydet.")
ADSIZ = "Instagram adını vermeyen kişiler toplu gönderime girmez, aynı kişi iki kez yazmış olabilir. Tek tek onayla."


class IstekHatasi(Exception):
    def __init__(self, mesaj, kod=400):
        super().__init__(mesaj)
        self.mesaj, self.kod = mesaj, kod


class Kapali(Exception):
    """Deneme açıldı ya da gönderim durduruldu; istek atılmadı."""


class Motor:
    def __init__(self, depo, env, kok=None, saat=time.time, zaman_asimi=20,
                 tarama_sn=TARAMA_SN, en_az_aralik=A.EN_AZ_ARALIK, aralik=None):
        self.depo, self.env, self.kok, self._saat = depo, env, kok, saat
        self.zaman_asimi, self.tarama_sn = zaman_asimi, tarama_sn
        self.en_az_aralik, self.aralik = en_az_aralik, aralik  # aralik: yalnız sahte sunucuyla
        self.kapi = threading.RLock()        # gönderim ile kip/deneme/onay değişimi aynı anda olmaz
        self.tur_kilidi = threading.Lock()   # iki tarama aynı anda olmaz
        self.dur = threading.Event()
        self.uyan = threading.Event()
        self.ig = None
        self.bagli = False
        self.sonraki_tarama = 0.0
        self.bekle = 0.0
        self.yenileme_bekle = 0.0
        self.sayaclar = {}                   # gönderi → (yorum sayısı, bu ana kadar yine de oku)
        self.taban_yerel = False             # taban bilgisayarın saatiyle yazıldı, ilk taramada düzelt
        self._acilis()

    # ---------- durum ----------
    def simdi(self):
        return self._saat() + (self.ig.saat_farki if self.ig else 0.0)

    @property
    def kip(self):
        return self.depo.al("kip", "onay")

    @property
    def deneme(self):
        return self.depo.al("deneme", True)

    @property
    def hesap(self):
        return self.depo.al("hesap")

    def ayarlar(self):
        return {**A.VARSAYILAN, **self.depo.al("ayarlar", {})}

    def _hata_yaz(self, tur, mesaj):
        self.depo.koy("son_hata", {"tur": tur, "zaman": iso(self.simdi()), "mesaj": mesaj})

    def _acilis(self):
        d, simdi = self.depo, self._saat()
        # Kısa kapanmada (24 saat) aradaki yorumlar kaçmasın; uzun aradan sonra eskiler işlenmesin.
        son = d.al("son_tarama")
        if d.al("taban") is None or son is None or simdi - son > GUN:
            d.koy("taban", simdi)
            self.taban_yerel = True
        d.yaz("UPDATE kisi SET yorum_adimi='belirsiz' WHERE yorum_adimi='denendi'")
        d.yaz("UPDATE kisi SET ilk_adimi='belirsiz', durum='hata', hata=? WHERE ilk_adimi='denendi'", BELIRSIZ)
        d.yaz("UPDATE kisi SET ikinci_adimi='belirsiz', durum='hata', hata=? WHERE ikinci_adimi='denendi'", BELIRSIZ)
        self.env.izni_daralt()
        anahtar = self.env.oku(ANAHTAR_ADI)
        if anahtar:
            self.ig = self._istemci(anahtar)
            self.bagli = bool(self.hesap) and d.al("anahtar_izi") == self._iz(anahtar) \
                and not d.al("anahtar_gecersiz", False)

    def _istemci(self, anahtar):
        return Instagram(anahtar, self.kok, self.zaman_asimi)

    @staticmethod
    def _iz(anahtar):
        return hashlib.sha256(anahtar.encode()).hexdigest()[:16]

    def durum(self):
        h = self.hesap or {}
        s = self.depo.tek(
            "SELECT COUNT(*) yazan, COALESCE(SUM(durum='bekliyor'),0) bekleyen,"
            " COALESCE(SUM(ilk_zaman IS NOT NULL),0) gonderilen,"
            " COALESCE(SUM(cevap_zamani IS NOT NULL),0) cevap_yazan,"
            " COALESCE(SUM(durum='hata'),0) hata FROM kisi WHERE hesap=?", h.get("id", ""))
        hata = self.depo.al("son_hata")
        calisiyor = self.bagli and self.kip != "durduruldu"
        return {
            "bagli": self.bagli, "hesap": h.get("ad"), "kip": self.kip, "deneme": self.deneme,
            "son_tarama": iso(self.depo.al("son_tarama")),
            "sonraki_tarama": iso(max(self.sonraki_tarama, self.simdi())) if calisiyor else None,
            "sayac": s,
            "son_hata": {"zaman": hata["zaman"], "mesaj": hata["mesaj"]} if hata else None,
        }

    def kisiler(self):
        satirlar = self.depo.sorgu(
            "SELECT * FROM kisi WHERE hesap=? ORDER BY yorum_zamani DESC, id DESC",
            (self.hesap or {}).get("id", ""))
        return [{
            "id": k["id"], "kullanici": k["kullanici"], "yorum": k["yorum"],
            "yorum_zamani": iso(k["yorum_zamani"]), "gonderi": k["gonderi"],
            "gonderi_link": k["gonderi_link"], "durum": k["durum"], "yorum_cevabi": k["yorum_cevabi"],
            "ilk_mesaj_zamani": iso(k["ilk_zaman"]), "ikinci_mesaj_zamani": iso(k["ikinci_zaman"]),
            "hata": k["hata"], "deneme": bool(k["deneme"]), "eslesme": k["eslesme"],
            "adsiz": self._adsiz(k),
        } for k in satirlar]

    # ---------- kullanıcının istekleri ----------
    def ayar_kaydet(self, gelen):
        try:
            yeni = A.denetle(self.ayarlar(), gelen)
        except A.AyarHatasi as e:
            raise IstekHatasi(str(e)) from None
        yer_tutucu = A.yer_tutucu_var(yeni["ikinci_mesaj"])
        if yer_tutucu and not self.deneme:
            raise IstekHatasi("Deneme kapalı, mesajlar gerçek. " + BAGLANTI_YOK)
        self.depo.koy("ayarlar", yeni)
        if not yer_tutucu and (self.depo.al("son_hata") or {}).get("tur") == "yer_tutucu":
            self.depo.koy("son_hata", None)
        self.uyan.set()
        return yeni

    def baglan(self, anahtar):
        anahtar = re.sub(r"^Bearer\s+", "", anahtar.strip()) if isinstance(anahtar, str) else ""
        if not re.fullmatch(r"[A-Za-z0-9_\-.|~+/=]{8,4096}", anahtar):
            raise IstekHatasi("Bu bir Instagram anahtarına benzemiyor. Meta panelindeki anahtarın tamamını yapıştır.")
        ig = self._istemci(anahtar)
        try:
            ben = ig.ben()
        except InstagramHatasi as e:
            raise IstekHatasi(e.mesaj) from None
        with self.kapi:
            self.env.yaz(ANAHTAR_ADI, anahtar)
            self._hesabi_kur(ig, anahtar, ben)
        self.uyan.set()
        return {"bagli": True, "hesap": ben["ad"]}

    def _hesabi_kur(self, ig, anahtar, ben):
        eski = self.hesap
        self.ig = ig
        if eski and eski["id"] != ben["id"]:
            self.depo.koy("taban", self.simdi())
            self.taban_yerel = False
        self.depo.koy("hesap", ben)
        if self.depo.al("anahtar_izi") != self._iz(anahtar):
            self.depo.koy("anahtar_izi", self._iz(anahtar))
            self.depo.koy("anahtar_zamani", self.simdi())
            self.depo.koy("yenilendi", False)
        self.depo.koy("anahtar_gecersiz", False)
        self.depo.koy("son_hata", None)
        self.bagli, self.sonraki_tarama, self.bekle = True, 0.0, 0.0

    def kip_sec(self, kip):
        if kip not in KIPLER:
            raise IstekHatasi("Kip onay, otomatik ya da durduruldu olabilir.")
        if kip != "otomatik":
            self.depo.koy("kip", kip)  # önce kapat, sonra yoldaki isteğin bitmesini bekle
        with self.kapi:
            if kip == "otomatik" and self.kip != "otomatik":  # bundan önce yazanlar onaya düşer
                self.depo.koy("oto_taban", int(self.simdi()))
            self.depo.koy("kip", kip)
            if kip == "onay":  # insanın onaylamadığı kimse onay kipinde sırada kalmaz
                self.depo.yaz("UPDATE kisi SET durum='bekliyor', onay=NULL "
                              "WHERE durum='sirada' AND onay='oto' AND ilk_adimi IS NULL")
            if kip != "durduruldu" and self.bagli:
                self.depo.koy("son_hata", None)
                self.bekle = 0.0
        self.uyan.set()

    def deneme_sec(self, acik):
        if not isinstance(acik, bool):
            raise IstekHatasi("Deneme için açık ya da kapalı seçilmeli.")
        if acik:
            self.depo.koy("deneme", True)
        with self.kapi:
            if not acik and A.yer_tutucu_var(self.ayarlar()["ikinci_mesaj"]):
                raise IstekHatasi("Deneme kapatılmadı. " + BAGLANTI_YOK, 409)
            if self.deneme and not acik:
                # Denemede verilen onay gerçek gönderim sayılmaz: herkes yeniden onaya döner.
                self.depo.yaz(
                    "UPDATE kisi SET durum='bekliyor', onay=NULL, deneme=0, ilk_zaman=NULL, hata=NULL,"
                    " yorum_cevabi=CASE WHEN yorum_adimi IS NULL THEN NULL ELSE yorum_cevabi END"
                    " WHERE ilk_adimi IS NULL AND (deneme=1 OR durum='sirada')")
            self.depo.koy("deneme", acik)
        self.uyan.set()

    def onayla(self, idler):
        hesap = (self.hesap or {}).get("id", "")
        with self.kapi:
            toplu = idler == "tumu"
            if toplu:
                idler = [k["id"] for k in self.depo.sorgu(
                    "SELECT id FROM kisi WHERE hesap=? AND durum='bekliyor' ORDER BY yorum_zamani", hesap)]
                if not idler:
                    raise IstekHatasi("Onay bekleyen kimse yok.", 409)
            if not isinstance(idler, list) or not idler:
                raise IstekHatasi("Onaylanacak kişi seçilmedi.")
            onaylanan, neden, toplu = 0, None, toplu or len(idler) > 1
            for kimlik in idler:
                k = self._kisi(kimlik)
                if toplu and self._adsiz(k):
                    neden = ADSIZ
                elif k["durum"] == "hata" and k["ilk_adimi"] == "tamam" and k["ikinci_adimi"] == "hata":
                    onaylanan += self.depo.yaz(
                        "UPDATE kisi SET durum='cevap_yazdi', ikinci_adimi=NULL, hata=NULL WHERE id=?", k["id"])
                elif k["ilk_adimi"] == "belirsiz" or k["ikinci_adimi"] == "belirsiz":
                    neden = "Bu kişiye mesajın gidip gitmediği belirsiz. İki kez gitmesin diye yeniden gönderilmez."
                elif k["durum"] in ("bekliyor", "atlandi", "hata") and k["ilk_adimi"] in (None, "hata"):
                    onaylanan += self.depo.yaz(
                        "UPDATE kisi SET durum='sirada', onay='el', sira_zamani=?, ilk_adimi=NULL, hata=NULL"
                        " WHERE id=?", self.simdi(), k["id"])
                else:
                    neden = "Bu kişi zaten sırada ya da mesajı gitmiş."
            if not onaylanan:
                raise IstekHatasi(neden, 409)
        self.uyan.set()
        return {"onaylanan": onaylanan}

    def atla(self, kimlik):
        with self.kapi:
            k = self._kisi(kimlik)
            if k["ilk_adimi"] not in (None, "hata") or k["ilk_zaman"]:
                raise IstekHatasi("Bu kişiye mesaj gitmiş, artık atlanamaz.", 409)
            self.depo.yaz("UPDATE kisi SET durum='atlandi', onay=NULL, hata=NULL WHERE id=?", k["id"])

    @staticmethod
    def _adsiz(k):
        return not (k["kisi_id"] or k["kullanici"])

    def _kisi(self, kimlik):
        try:
            if isinstance(kimlik, bool):
                raise ValueError
            kimlik = int(kimlik)
            k = self.depo.tek("SELECT * FROM kisi WHERE id=? AND hesap=?", kimlik,
                              (self.hesap or {}).get("id", ""))
        except (TypeError, ValueError, OverflowError):
            raise IstekHatasi("Kişi numarası geçersiz.") from None
        if not k:
            raise IstekHatasi("Bu kişi listede yok.", 404)
        return k

    # ---------- tarama ----------
    def tara(self):
        if not self.bagli:
            raise IstekHatasi("Önce Instagram hesabını bağla.", 409)
        with self.tur_kilidi:
            self.sonraki_tarama = self.simdi() + self.tarama_sn
            try:
                yeni = self._yorumlari_oku()
                self._cevaplari_oku()
            except InstagramHatasi as e:
                self._okuma_hatasi(e)
                return False
            self.depo.koy("son_tarama", self.simdi())
            if (self.depo.al("son_hata") or {}).get("tur") == "gecici":
                self.depo.koy("son_hata", None)
            gunluk(f"Yorumlara bakıldı, {yeni} yeni kişi.")
        self.uyan.set()
        return True

    def _okuma_hatasi(self, e):
        if e.tur in ("oran", "izin", "anahtar"):
            self._durdur(e)
        else:
            self._hata_yaz("gecici", e.mesaj)
            gunluk("Tarama tamamlanamadı: " + e.mesaj)

    def _durdur(self, e):
        self.depo.koy("kip", "durduruldu")
        self._hata_yaz(e.tur, e.mesaj)
        if e.tur == "anahtar":
            self.bagli = False
            self.depo.koy("anahtar_gecersiz", True)
        gunluk("Gönderim durdu: " + e.mesaj)

    def _yorumlari_oku(self):
        hesap, kelime = self.hesap, self.ayarlar()["kelime"]
        gonderiler = self.ig.gonderiler(hesap["id"])
        if self.taban_yerel:  # Instagram'ın saati ancak ilk cevapla öğrenilir
            self.depo.koy("taban", self.depo.al("taban") + self.ig.saat_farki)
            self.taban_yerel = False
        taban = int(self.depo.al("taban"))
        bulunan, aksayan, okunan = [], 0, {}
        for sira, g in enumerate(gonderiler):
            gid, sayi = str(g["id"]), g.get("comments_count")
            eski, oku_bitis = self.sayaclar.get(gid, (0, 0.0))
            degisti = sayi != eski
            # İlk 10 gönderi hep okunur; eskiler yalnız yorum sayısı değişince ve sonraki 10 dakika
            # (Instagram sayıyı yorumdan önce artırabilir).
            if sira >= 10 and sayi is not None and not degisti and self._saat() >= oku_bitis:
                continue
            okunan[gid] = (sayi, self._saat() + 600 if degisti else oku_bitis)
            imlec = None
            for _ in range(5):  # tek turda gönderi başına en çok 250 yorum
                try:
                    sayfa, imlec = self.ig.yorumlar(str(g["id"]), imlec)
                except InstagramHatasi as e:
                    # Yorumu kapalı, silinmiş ya da o an cevap vermeyen TEK gönderi ötekileri durdurmaz.
                    aksayan += e.tur == "gecici"
                    if e.tur not in ("kisi", "gecici") or aksayan > 1:
                        raise
                    if e.tur == "gecici":
                        okunan.pop(gid, None)
                    break
                yeni = []
                for y in sayfa:
                    an = zaman_oku(y.get("timestamp"))
                    if an is not None and an >= taban and not self.depo.tek(
                            "SELECT 1 FROM gorulen WHERE yorum_id=?", str(y["id"])):
                        yeni.append((an, y, g))
                bulunan += yeni
                if not yeni or not imlec:
                    break
        bulunan.sort(key=lambda b: b[0])
        yeni_kisi = sum(self._yorumu_isle(hesap, kelime, *b) for b in bulunan)
        self.sayaclar.update(okunan)  # en sonda: yarıda kalan tur baştan okunur
        return yeni_kisi

    def _bizim(self, hesap, kisi_id, ad):
        return (kisi_id and kisi_id in (hesap["id"], hesap.get("uygulama_id"))) or \
            (ad and ad.casefold() == hesap["ad"].casefold())

    def _yorumu_isle(self, hesap, kelime, an, y, g):
        """Yeni kişi eklendiyse 1 döner."""
        yid, kim = str(y["id"]), y.get("from") or {}
        kisi_id = str(kim.get("id") or "") or None
        ad = kim.get("username") or y.get("username") or ""
        with self.kapi:
            if not self.depo.yaz("INSERT OR IGNORE INTO gorulen VALUES(?)", yid):
                return 0
            tur = esles(y.get("text"), kelime)
            if not tur or self._bizim(hesap, kisi_id, ad):
                return 0
            oto = tur == "tam" and self.kip == "otomatik" and bool(kisi_id or ad) \
                and an >= self.depo.al("oto_taban", 0)
            durum, onay = ("sirada", "oto") if oto else ("bekliyor", None)
            alanlar = (yid, y.get("text") or "", an, (g.get("caption") or "").strip()[:80],
                       g.get("permalink") or "", tur, durum, onay, self.simdi())
            var = self.depo.tek(
                "SELECT * FROM kisi WHERE hesap=? AND ((? IS NOT NULL AND ? IN (kisi_id, alici_id))"
                " OR (?<>'' AND kullanici=? COLLATE NOCASE))", hesap["id"], kisi_id, kisi_id, ad, ad)
            if var:
                # Önce cümle içinde geçirmiş, sonra açıkça istemiş: bekleyen kayıt yeni yoruma taşınır.
                if var["durum"] == "bekliyor" and var["eslesme"] == "gecer" and tur == "tam" \
                        and not var["yorum_adimi"]:
                    self.depo.yaz("UPDATE kisi SET yorum_id=?, yorum=?, yorum_zamani=?, gonderi=?,"
                                  " gonderi_link=?, eslesme=?, durum=?, onay=?, sira_zamani=? WHERE id=?",
                                  *alanlar, var["id"])
                return 0
            self.depo.yaz("INSERT INTO kisi(yorum_id,yorum,yorum_zamani,gonderi,gonderi_link,eslesme,"
                          "durum,onay,sira_zamani,hesap,kisi_id,kullanici) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                          *alanlar, hesap["id"], kisi_id, ad)
            return 1

    def _cevaplari_oku(self):
        """İlk mesajı alanlardan en çok 20 kişinin sohbetine bakar; en uzun süredir bakılmayan önce."""
        for k in self.depo.sorgu(
                "SELECT * FROM kisi WHERE hesap=? AND durum='gonderildi' AND ilk_adimi='tamam'"
                " AND alici_id IS NOT NULL AND ilk_zaman>? ORDER BY COALESCE(kontrol_zamani,0) LIMIT 20",
                self.hesap["id"], self.simdi() - 7 * GUN):
            if self.dur.is_set():
                return
            self.depo.yaz("UPDATE kisi SET kontrol_zamani=? WHERE id=?", self.simdi(), k["id"])
            try:
                mesajlar = [(zaman_oku(z), m) for z, m in self.ig.kisinin_mesajlari(self.hesap["id"], k["alici_id"])]
            except InstagramHatasi as e:
                if e.tur == "kisi":
                    continue
                raise
            sonra = [(z, m) for z, m in mesajlar if z is not None and z >= int(k["ilk_zaman"])]
            if sonra:
                ret = any(istemiyor(m) for _, m in sonra)
                self.depo.yaz("UPDATE kisi SET durum='cevap_yazdi', cevap_zamani=?, ikinci_adimi=?, hata=?"
                              " WHERE id=? AND durum='gonderildi'", max(z for z, _ in sonra),
                              "istemedi" if ret else None,
                              "Kişi istemediğini yazdı, ikinci mesaj gönderilmedi." if ret else k["hata"], k["id"])
            if not self.ig.yerel:
                self.dur.wait(1.0)  # sohbet okuma sınırı saniyede 2 istek

    # ---------- gönderim ----------
    def _kapidan(self, istek):
        """Instagram'a yazan TEK yol. Deneme açıksa ya da durdurulduysa istek çıkmaz."""
        if self.deneme or self.kip == "durduruldu" or not self.bagli:
            raise Kapali()
        return istek()

    def _adim(self, k, sutun, kosul, istek):
        """Adımı kapar, isteği atar, sonucu yazar. 'tamam' | 'belirsiz' | 'hata' | None (sonra dene)."""
        if not self.depo.yaz(f"UPDATE kisi SET {sutun}='denendi' WHERE id=? AND {sutun} IS NULL AND {kosul}",
                             k["id"]):
            return None, None
        try:
            cevap, hata, sonuc = self._kapidan(istek), None, "tamam"
        except Kapali:
            self.depo.yaz(f"UPDATE kisi SET {sutun}=NULL WHERE id=?", k["id"])
            raise
        except InstagramHatasi as e:
            cevap, hata = None, e
            sonuc = {"belirsiz": "belirsiz", "kisi": "hata"}.get(e.tur)
        self.depo.yaz(f"UPDATE kisi SET {sutun}=? WHERE id=?", sonuc, k["id"])
        if hata and sonuc is None:  # istek kabul edilmedi ya da hiç çıkmadı: kişi sırada kalır
            if hata.tur == "gitmedi":
                self._hata_yaz("gecici", hata.mesaj)
                self.bekle = self.simdi() + 60
            else:
                self._durdur(hata)
            raise Kapali()
        return sonuc, hata or cevap

    def _yer_tutucu_engeli(self):
        """Eski sürümde ayar kaydetmeden gerçeğe geçilmişse: yer tutucu kimseye gitmez, kişiler sırada bekler."""
        if self.deneme or not A.yer_tutucu_var(self.ayarlar()["ikinci_mesaj"]):
            return False
        if (self.depo.al("son_hata") or {}).get("tur") != "yer_tutucu":
            self._hata_yaz("yer_tutucu", "Mesajlar bekliyor. " + BAGLANTI_YOK)
        return True

    def _hiz_uygun(self):
        a, hesap, simdi = self.ayarlar(), self.hesap["id"], self.simdi()
        aralik = self.aralik if self.aralik is not None else max(a["aralik_sn"], self.en_az_aralik)
        s = self.depo.tek("SELECT MAX(zaman) son, COALESCE(SUM(zaman>?),0) adet FROM gonderim"
                          " WHERE hesap=? AND deneme=?", simdi - 3600, hesap, int(self.deneme))
        return (s["son"] is None or simdi - s["son"] >= aralik) and s["adet"] < a["saatlik_sinir"]

    def ilk_gonder(self):
        """Sıradaki TEK kişi: önce yorum cevabı, sonra ilk mesaj."""
        with self.kapi:
            if not self.bagli or self.kip == "durduruldu" or self.simdi() < self.bekle or not self._hiz_uygun():
                return False
            k = self.depo.tek("SELECT * FROM kisi WHERE hesap=? AND durum='sirada' AND ilk_adimi IS NULL"
                              " ORDER BY sira_zamani, id LIMIT 1", self.hesap["id"])
            if not k or self._yer_tutucu_engeli():
                return False
            if k["kisi_id"] and self.depo.tek("SELECT 1 FROM kisi WHERE hesap=? AND alici_id=? AND id<>?",
                                              self.hesap["id"], k["kisi_id"], k["id"]):
                self.depo.yaz("UPDATE kisi SET durum='atlandi', onay=NULL, hata=? WHERE id=?",
                              "Bu kişiye ilk mesaj başka bir yorumundan gitmiş, yeniden gönderilmedi.", k["id"])
                return True
            a = self.ayarlar()
            if self.simdi() - k["yorum_zamani"] >= 7 * GUN:
                self._kisi_hatasi(k, "Yorumun üzerinden 7 gün geçmiş; Instagram artık özel mesaja izin vermiyor.")
                return True
            if A.baglanti_var(a["ilk_mesaj"]):
                self._kisi_hatasi(k, "İlk mesajda bağlantı olamaz. Ayarlardan düzelt.")
                return True
            cevap = k["yorum_cevabi"] or a["yorum_cevaplari"][k["id"] % len(a["yorum_cevaplari"])]
            deneme = self.deneme
            if deneme:
                self.depo.yaz("UPDATE kisi SET durum='gonderildi', deneme=1, ilk_zaman=?, yorum_cevabi=?"
                              " WHERE id=?", self.simdi(), cevap, k["id"])
                self._gonderim_say(k, 1)
                gunluk("Deneme: 1 kişi işlendi, Instagram'a istek gitmedi.")
                return True
            try:
                if not k["yorum_adimi"]:
                    sonuc, _ = self._adim(k, "yorum_adimi", "durum='sirada'",
                                          lambda: self.ig.yoruma_cevap(k["yorum_id"], cevap))
                    self.depo.yaz("UPDATE kisi SET yorum_cevabi=?, hata=? WHERE id=?",
                                  cevap if sonuc == "tamam" else None,
                                  {"belirsiz": "Yorum cevabının gidip gitmediği belirsiz, yeniden yazılmadı.",
                                   "hata": "Yorum cevabı yazılamadı."}.get(sonuc), k["id"])
                    if sonuc == "belirsiz":  # hat kötüyken özel mesajı da harcama, biraz sonra dene
                        self._hata_yaz("kisi", "Bir yorum cevabının gidip gitmediği belirsiz; yeniden yazılmadı.")
                        self.bekle = self.simdi() + 60
                        return False
                sonuc, veri = self._adim(k, "ilk_adimi", "durum='sirada'",
                                         lambda: self.ig.ilk_mesaj(self.hesap["id"], k["yorum_id"], a["ilk_mesaj"]))
            except Kapali:
                return False
            if sonuc is None:
                return False
            self._gonderim_say(k, 0)
            if sonuc == "tamam":
                alici = str(veri.get("recipient_id") or "") or None
                self.depo.yaz("UPDATE kisi SET durum='gonderildi', ilk_zaman=?, alici_id=? WHERE id=?",
                              self.simdi(), alici, k["id"])
                gunluk("1 kişiye ilk mesaj gitti.")
            else:
                self._kisi_hatasi(k, BELIRSIZ if sonuc == "belirsiz" else veri.mesaj)
            return True

    def ikinci_gonder(self):
        """Cevap yazan TEK kişiye ikinci mesaj. Karşı taraf yazdığı için aralık beklenmez."""
        with self.kapi:
            if not self.bagli or self.deneme or self.kip == "durduruldu" or self.simdi() < self.bekle:
                return False
            k = self.depo.tek("SELECT * FROM kisi WHERE hesap=? AND durum='cevap_yazdi' AND ikinci_adimi IS NULL"
                              " ORDER BY cevap_zamani LIMIT 1", self.hesap["id"])
            if not k:
                return False
            if self.depo.tek("SELECT 1 FROM kisi WHERE hesap=? AND alici_id=? AND id<>? AND ikinci_adimi"
                             " IN ('denendi','tamam','belirsiz','istemedi')", self.hesap["id"], k["alici_id"], k["id"]):
                self.depo.yaz("UPDATE kisi SET ikinci_adimi='ayni', hata=? WHERE id=?",
                              "Aynı kişi listede iki kez var, ikinci mesaj yeniden gönderilmedi.", k["id"])
                return True
            if self.simdi() - k["cevap_zamani"] >= GUN:
                self.depo.yaz("UPDATE kisi SET ikinci_adimi='hata' WHERE id=?", k["id"])
                self._kisi_hatasi(k, "Kişi cevap yazalı 24 saat geçmiş; Instagram ikinci mesaja izin vermiyor.")
                return True
            if self._yer_tutucu_engeli():
                return False
            metin = self.ayarlar()["ikinci_mesaj"]
            try:
                sonuc, veri = self._adim(k, "ikinci_adimi", "durum='cevap_yazdi'",
                                         lambda: self.ig.ikinci_mesaj(self.hesap["id"], k["alici_id"], metin))
            except Kapali:
                return False
            if sonuc == "tamam":
                self.depo.yaz("UPDATE kisi SET durum='link_gitti', ikinci_zaman=? WHERE id=?",
                              self.simdi(), k["id"])
                gunluk("1 kişiye ikinci mesaj gitti.")
            elif sonuc:
                self._kisi_hatasi(k, BELIRSIZ if sonuc == "belirsiz" else veri.mesaj)
            return sonuc is not None

    def _gonderim_say(self, k, deneme):
        self.depo.yaz("INSERT INTO gonderim(hesap,kisi,zaman,deneme) VALUES(?,?,?,?)",
                      self.hesap["id"], k["id"], self.simdi(), deneme)

    def _kisi_hatasi(self, k, mesaj):
        self.depo.yaz("UPDATE kisi SET durum='hata', hata=? WHERE id=?", mesaj, k["id"])
        self._hata_yaz("kisi", mesaj)
        gunluk("Bir kişide sorun çıktı: " + mesaj)

    # ---------- arka plan ----------
    def _hesabi_dogrula(self):
        """.env elle doldurulduysa ilk turda hesabı tanır."""
        anahtar = self.env.oku(ANAHTAR_ADI)
        if not anahtar or self.depo.al("anahtar_gecersiz", False) and self.depo.al("anahtar_izi") == self._iz(anahtar):
            return
        ig = self._istemci(anahtar)
        try:
            ben = ig.ben()
        except InstagramHatasi as e:
            if e.tur == "anahtar":
                self.depo.koy("anahtar_izi", self._iz(anahtar))
            self._okuma_hatasi(e)
            return
        with self.kapi:
            self._hesabi_kur(ig, anahtar, ben)

    def _anahtari_yenile(self):
        """Instagram login anahtarı 60 gün yaşar, en erken 24 saatlikken yenilenir. İlk yenileme 25. saatte,
        sonra haftada bir. Unified login anahtarı yenilenmez: süresi Meta'daki ayara bağlı, biterse yeniden bağlanır."""
        if self.ig.unified:
            return
        simdi = self.simdi()
        bekleme = 7 * GUN if self.depo.al("yenilendi") else 25 * 3600
        if simdi < self.yenileme_bekle or simdi - (self.depo.al("anahtar_zamani") or simdi) < bekleme:
            return
        self.yenileme_bekle = simdi + 6 * 3600
        try:
            yeni = self.ig.anahtar_yenile()
        except InstagramHatasi:
            gunluk("Anahtar yenilenemedi, 6 saat sonra yeniden denenecek.")
            return
        if not yeni:
            return
        with self.kapi:
            self.env.yaz(ANAHTAR_ADI, yeni)
            self.ig = self._istemci(yeni)
            self.depo.koy("anahtar_izi", self._iz(yeni))
            self.depo.koy("anahtar_zamani", simdi)
            self.depo.koy("yenilendi", True)
        gunluk("Anahtar yenilendi.")

    def tur(self):
        """Arka plan işçisinin tek adımı."""
        if not self.bagli:
            if self.simdi() >= self.sonraki_tarama:
                self.sonraki_tarama = self.simdi() + self.tarama_sn
                self._hesabi_dogrula()
            return
        self._anahtari_yenile()
        if self.kip == "durduruldu":
            return
        if self.simdi() >= self.sonraki_tarama:
            self.tara()
        self.ikinci_gonder()
        self.ilk_gonder()

    def calis(self):
        while not self.dur.is_set():
            self.uyan.clear()
            try:
                self.tur()
            except IstekHatasi:
                pass  # tarama başlarken bağlantı koptu
            except Exception as e:  # işçi ölürse araç sessizce durur; tür adı kişi bilgisi taşımaz
                gunluk(f"Beklenmeyen sorun: {type(e).__name__}")
                self._hata_yaz("gecici", "Araçta beklenmeyen bir sorun oldu, kendisi yeniden deneyecek.")
                self.dur.wait(10)
            self.uyan.wait(1.0)

    def kapat(self):
        self.dur.set()
        self.uyan.set()
