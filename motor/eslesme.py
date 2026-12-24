"""Yorum kelimeyi istiyor mu? 'tam' = kendiliğinden gönderilebilir, 'gecer' = insan baksın."""
import re
import unicodedata

ISTEK = set("""istiyorum istiyom istiyoruz isterim isteriz istedim lutfen lutfn rica
gonder gonderin gonderir gonderirmisin gonderebilir gondersene gonderirseniz
at atin atar atarmisin atabilir atsana yolla yollar yollayin yollarmisin yollayabilir yollasana
ver verir verin versene alabilir alayim almak ilet iletir iletin paylas paylasir
please pls plz send want""".split())
DOLGU = set("""bana banada bende ben bize biz da de dm dmden den mesaj ozel link linki linkini
misin misiniz musun musunuz miyim miyiz ederim ediyorum olur
abi abim abla hocam hoca kardesim ustam usta selam selamlar merhaba slm mrb
tesekkurler tesekkur sagol sagolun simdiden hemen me the it""".split())
OLUMSUZ_SIMGE = re.compile("[❌❎✖✗✘👎🚫⛔🛑🙅🖕]")
RET = set("""istemiyorum istemiyom istemiyoruz istemem istemez istemedim ilgilenmiyorum hayir sikayet
yazma yazmayin yazmayiniz gonderme gondermeyin gondermeyiniz atma atmayin atmayiniz yollama yollamayin
stop unsubscribe""".split())
EKLER = r"(?:y?[iıuü]|y?[eaEA]|[dt][ea]n|n?[iıuü]n)"


def _tekle(kelime):
    """'lütfennn' ile 'lütfen' aynı sayılsın."""
    return re.sub(r"(.)\1+", r"\1", kelime)


_ISTEK = {_tekle(k) for k in ISTEK}
_DOLGU = {_tekle(k) for k in DOLGU}
_RET = {_tekle(k) for k in RET}


def sadelestir(metin):
    """Harf farklarını kaldırır: OTODM, otodm, Ötödm ve süslü yazı tipleri aynı olur."""
    acik = unicodedata.normalize("NFKD", str(metin or ""))
    acik = "".join(h for h in acik if not unicodedata.combining(h)
                   and unicodedata.category(h) != "Cf")
    return acik.casefold().replace("ı", "i")


def kelime_sade(kelime):
    return re.sub(r"[\W_]+", "", sadelestir(kelime))


def istemiyor(mesaj):
    """İlk mesaja gelen cevap 'bana yazma' diyor mu? Kuşkuda True: fazladan mesaj, eksik mesajdan kötüdür."""
    if OLUMSUZ_SIMGE.search(str(mesaj or "")):
        return True
    kelimeler = [_tekle(k) for k in re.findall(r"[^\W_]+", sadelestir(mesaj))]
    duz = " ".join(kelimeler)
    return any(k in _RET for k in kelimeler) or duz in ("yok", "dur", "no") or \
        bool(re.search(r"\bgerek yok\b|\brahatsiz etme|m[ae]y[ie] birak", duz))


def esles(yorum, kelime):
    """'tam', 'gecer' ya da None döner."""
    sonuc = _esles(yorum, kelime)
    return "gecer" if sonuc and OLUMSUZ_SIMGE.search(str(yorum)) else sonuc


def _esles(yorum, kelime):
    aranan = kelime_sade(kelime)
    if not aranan:
        return None
    duz = sadelestir(yorum)
    duz = re.sub(r"@[\w.]+", " \x00 ", duz)  # etiketlenen arkadaş: kelime sayılmaz, 'tam'ı bozar
    duz = re.sub(r"(?<=\w)['’‘`´]" + EKLER + r"\b", " ", duz)  # OTODM'yi
    parcalar = re.findall(r"[^\W_]+|\x00", duz)

    kalan, bulundu, benzer, i = [], False, False, 0
    while i < len(parcalar):
        birlesik, son = "", None
        for j in range(i, len(parcalar)):
            birlesik += parcalar[j]
            if birlesik == aranan:
                son = j
                break
            if len(birlesik) > len(aranan):
                # "otodmyi", "oto dmmm": kelime var ama birebir değil
                if birlesik.startswith(aranan) and (j == i or len(aranan) >= 5):
                    benzer = True
                break
        if son is None:
            kalan.append(parcalar[i])
            i += 1
        else:
            bulundu = True
            i = son + 1
    if not bulundu:
        return "gecer" if benzer else None
    if not kalan:
        return "tam"
    tekler = [_tekle(k) for k in kalan]
    if all(k in _ISTEK or k in _DOLGU for k in tekler) and any(k in _ISTEK for k in tekler):
        return "tam"
    return "gecer"
