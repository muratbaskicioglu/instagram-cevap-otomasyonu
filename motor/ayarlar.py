"""Başlangıç ayarları ve kayıttan önceki denetim."""
import re

from .eslesme import kelime_sade

EN_AZ_ARALIK = 120
MESAJ_BAYT = 1000
YER_TUTUCU = "Buraya kendi bağlantını yaz"  # arayuz/uygulama.js ile aynı
VARSAYILAN = {
    "kelime": "OTODM",
    "yorum_cevaplari": ["Mesaj attım 🚀", "DM kutuna bak 👀", "Yolladım, mesaj isteklerine de bak 🙌"],
    "ilk_mesaj": 'Selam! Yorumunu gördüm 👋 Bağlantıyı istiyorsan bana "evet" yaz, göndereyim.',
    "ikinci_mesaj": "Teşekkürler 🎉 İşte bağlantı: " + YER_TUTUCU,
    "aralik_sn": 300,
    "saatlik_sinir": 12,
}
_BAGLANTI = re.compile(
    r"[a-z][a-z0-9+.-]*://|\bwww\.|\b(?:[a-z0-9-]+\.)+"
    r"(?:com|net|org|info|io|co|app|dev|ai|me|ly|gg|gl|be|tv|to|cc|link|page|site|shop|store|online|"
    r"xyz|club|live|bio|academy|software|agency|digital|website|cloud|tech|solutions|services|systems|"
    r"network|education|training|courses|tr|de|uk|eu|us|biz|so|sh|im|in|is|it|nl|fr)(?![a-z0-9çğıöşü])"
    r"|\b(?:[a-z0-9-]+\.)+[a-z]{2,}/\S"
    r"|[a-z0-9]\s*(?:\s\.|\[\.\]|\(\.\))\s*(?:com|net|org|io|co|app|dev|me|tr)\b", re.I)


class AyarHatasi(ValueError):
    pass


def baglanti_var(metin):
    return bool(_BAGLANTI.search(metin or ""))


def yer_tutucu_var(metin):
    return kelime_sade(YER_TUTUCU) in kelime_sade(metin)


def _metin(ad, deger, sinir_bayt):
    if not isinstance(deger, str) or not deger.strip():
        raise AyarHatasi(f"{ad} boş olamaz.")
    deger = deger.strip()
    if len(deger.encode("utf-8")) > sinir_bayt:
        raise AyarHatasi(f"{ad} çok uzun, biraz kısalt.")
    return deger


def _sayi(ad, deger, az, cok):
    if isinstance(deger, bool) or not isinstance(deger, (int, float)) or deger != int(deger):
        raise AyarHatasi(f"{ad} tam sayı olmalı.")
    if not az <= deger <= cok:
        raise AyarHatasi(f"{ad} {az} ile {cok} arasında olmalı.")
    return int(deger)


def denetle(eski, gelen):
    """Gönderilmeyen alan eski değerinde kalır; tek hata bütün kaydı reddeder."""
    y = {**eski, **{k: v for k, v in gelen.items() if k in VARSAYILAN}}
    y["kelime"] = _metin("Kelime", y["kelime"], 80)
    if len(kelime_sade(y["kelime"])) < 2:
        raise AyarHatasi("Kelimede en az iki harf ya da rakam olmalı.")
    if not isinstance(y["yorum_cevaplari"], list) or not 1 <= len(y["yorum_cevaplari"]) <= 20:
        raise AyarHatasi("1 ile 20 arasında yorum cevabı yaz.")
    y["yorum_cevaplari"] = [_metin("Yorum cevabı", c, 1000) for c in y["yorum_cevaplari"]]
    if any(len(c) > 300 for c in y["yorum_cevaplari"]):
        raise AyarHatasi("Yorum cevabı en çok 300 karakter olabilir.")
    y["ilk_mesaj"] = _metin("İlk mesaj", y["ilk_mesaj"], MESAJ_BAYT)
    if baglanti_var(y["ilk_mesaj"]):
        raise AyarHatasi("İlk mesajda bağlantı olamaz. Bağlantıyı ikinci mesaja koy.")
    y["ikinci_mesaj"] = _metin("İkinci mesaj", y["ikinci_mesaj"], MESAJ_BAYT)
    y["aralik_sn"] = _sayi("Mesaj aralığı", y["aralik_sn"], EN_AZ_ARALIK, 86400)
    y["saatlik_sinir"] = _sayi("Saatlik sınır", y["saatlik_sinir"], 1, 750)
    return y
