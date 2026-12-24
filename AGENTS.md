# Yapay zeka aracı için kurulum yönergesi

Bu klasördeki aracı kullanıcının kendi bilgisayarında kurmasına yardım ediyorsun. Kullanıcı kod bilmeyebilir: her seferinde tek adım söyle, yaptığını doğrula, sonra ilerle.

## Kesin kurallar

1. **Erişim anahtarını isteme.** Kullanıcı anahtarı yalnız aracın ekranındaki kutuya yapıştırır. Sohbete yapıştırırsa kullanma; Meta panelinden yenisini üretmesini söyle.
2. **`.env` dosyasını okuma, yazdırma, kopyalama, paylaşma.** Var olup olmadığına bakman yeter.
3. **Denemeyi kapatma, kipi "otomatik" yapma, mesaj onaylama.** Bunlar gerçek kişilere mesaj gönderir; kullanıcı ekrandan kendisi yapar. `POST /api/deneme`, `/api/kip`, `/api/onayla` çağrılarını sen atma.
4. Hız sınırını yükseltmeyi önerme. Sınır hatasında çözüm beklemektir.
5. Belgede olmayan söz verme. Kesin olmayan konular KURULUM.md bölüm 4'te yazılı.
6. Instagram'a kendin istek atma. Bağlantıyı yalnız araç kurar.

## Kurulum sırası

1. Python sürümüne bak: Mac'te `python3 --version`, Windows'ta `py -3 --version`. 3.9 ya da üstü gerekir. Yoksa https://www.python.org/downloads/ adresine yönlendir; Windows'ta "Add python.exe to PATH" işaretlenir. Ek paket kurma, araç yalnız standart kütüphaneyi kullanır.
2. KURULUM.md bölüm 1'i kullanıcıyla adım adım yürüt. Meta ve Instagram ekranlarını kullanıcı kullanır.
3. Aracı başlat: Mac'te `python3 otodm.py`, Windows'ta `py -3 otodm.py`. Çalıştığı sürece terminal açık kalır.
4. Kullanıcı http://127.0.0.1:8870 adresini açar ve anahtarı oradaki kutuya kendisi yapıştırır.
5. Durumu doğrula: `GET http://127.0.0.1:8870/api/durum`. `bagli: true`, `deneme: true`, `kip: "onay"` beklenir.
6. KURULUM.md bölüm 3'teki denemeyi anlat. Gerçeğe geçme kararını kullanıcıya bırak.

## Sorun çıkarsa

- `/api/durum` cevabındaki `son_hata.mesaj` nedeni Türkçe yazar. Önce ona, sonra KURULUM.md bölüm 5'e bak.
- 8870 doluysa araç zaten çalışıyor olabilir. Adresi açıp bak; kullanıcıya sormadan süreç kapatma.
- Araç yalnız bu bilgisayardan açılır. İnternete açma, tünel kurma.
- `/api/kisiler` gerçek kişilerin adlarını ve yorumlarını içerir. Gerekmedikçe çağırma, çıktısını sohbete dökme.

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `otodm.py`, `motor/` | Araç |
| `arayuz/` | Ekran |
| `.env` | Erişim anahtarı; ilk bağlantıda oluşur, paylaşılmaz |
| `.env.ornek` | Boş örnek |
| `veri/` | Yazan kişilerin kaydı ve günlük; paylaşılmaz, içeriği sohbete dökülmez |
| `testler/` | Sahte sunucuyla çalışan testler |
