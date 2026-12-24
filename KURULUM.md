# Kurulum

Kod bilmen gerekmiyor. Sırayla git:

1. [Instagram hesabını bağla](#1-instagram-hesabını-bağla)
2. [Aracı çalıştır](#2-aracı-çalıştır)
3. [Deneme yap, sonra gerçeğe geç](#3-deneme-yap-sonra-gerçeğe-geç)
4. [Bilmen gereken sınırlar](#4-bilmen-gereken-sınırlar)
5. [Takılırsan](#5-takılırsan)

Meta panelindeki düğme adları İngilizce yazıldı. Meta bu ekranları sık değiştirir; ad birebir tutmuyorsa en yakınını seç.

---

## 1. Instagram hesabını bağla

Bu bölümün sonunda elinde bir **erişim anahtarı** olacak: aracın senin hesabın adına yorum okuyup mesaj atmasını sağlayan uzun bir yazı.

> **Anahtar şifre gibidir.** Kimseye gönderme, sohbete ya da yapay zeka aracına yapıştırma. Ekranını paylaşıyorsan **adım 1.5'ten önce paylaşımı durdur**, anahtarı araca yapıştırınca geri aç.

### 1.1 Instagram'da iki ayarı kontrol et

Telefonda, Instagram uygulamasında:

- [ ] **Hesabın profesyonel ve herkese açık olsun.** İşletme ya da içerik üreticisi, ikisi de olur. Değilse: Ayarlar → **Hesap türü ve araçlar** → **Profesyonel hesaba geç**. Gizli hesap bu geçişte herkese açık olur ve bekleyen takip istekleri kabul edilir. Facebook Sayfası bağlaman gerekmez.
- [ ] **Mesajlara erişim açık olsun.** Ayarlar → **Mesajlar ve hikaye yanıtları** → **Mesaj kontrolleri** → **Bağlı araçlar** → **Mesajlara erişime izin ver**. (İngilizcesi: Messages and story replies → Message controls → Connected tools → Allow access to messages.) Bu satırı göremiyorsan devam et, mesaj gitmezse buraya dön.

<sub>Kaynak: [profesyonel hesap şartı](https://developers.facebook.com/documentation/instagram-platform/overview) · [hesap türünü değiştirme](https://help.instagram.com/502981923235522) · [mesajlara erişim ayarı](https://developers.facebook.com/documentation/business-messaging/instagram-messaging/get-started)</sub>

### 1.2 Meta'da uygulama aç

"Uygulama" burada yalnız bir kayıttır; bir şey programlamayacaksın.

1. Bilgisayarda [developers.facebook.com/apps](https://developers.facebook.com/apps) adresini aç, Facebook hesabınla gir. İlk kez giriyorsan geliştirici kaydını tamamla.
2. Sağ üstte **Create App**'e bas.
3. Uygulama adı ve e-posta sorulunca doldur. Ad serbest, örneğin `Cevap Otomasyonum`.
4. Kullanım (use case) sorulunca **Manage messaging & content on Instagram**'ı seç.
5. İşletme (business portfolio) sorulunca **kendi işletmeni** seç. İşletmeye bağlı olmayan uygulamada bir sonraki adımdaki sayfa görünmez.
6. Uygulamayı oluştur. Facebook şifreni tekrar isteyebilir.

<sub>Kaynak: [Unified login kurulumu](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/get-started)</sub>

### 1.3 Unified login'i ayarla

Meta yeni uygulamalarda **API setup with Instagram login** seçeneğini kaldırdı. Yalnız **API setup with Unified login** görmen doğru.

1. **Use cases → Manage messaging & content on Instagram → Customize → API setup with Unified login** sayfasını aç.
2. **Configure your app** bölümünde **Create new configuration**'a bas.
3. Önizlemeyi aç, **Edit permissions**'a bas. Şu üçü kalsın, gerisini kaldırabilirsin:
   - `instagram_basic`: hesabını ve gönderilerini görme
   - `instagram_manage_comments`: yorumları okuma ve cevaplama
   - `instagram_manage_messages`: mesaj gönderme
4. **Use this configuration**'a bas.

**Redirect URL** başkalarının bağlanması içindir; boş bırak. Meta bunun kendi hesabın için gerekip gerekmediğini açıkça yazmıyor.

<sub>Kaynak: [yeni uygulamalarda Instagram login yok](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/migration-guide) · [Unified login kurulumu](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/get-started) · [izinler](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/permissions)</sub>

### 1.4 Hesabını davet et

1. Aynı sayfada **Generate access tokens** bölümünü aç, **Add account** ile Instagram hesabını **Instagram Tester** olarak davet et.
2. Bilgisayarda instagram.com'a o hesapla gir: **Settings → Website permissions → Apps and websites → Tester Invites**. Daveti kabul et.
3. Meta sayfasını yenile; hesabın tabloda görünür.

<sub>Kaynak: [Unified login kurulumu, 2. adım](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/get-started)</sub>

### 1.5 Anahtarı al

**Önce aracı aç** ([bölüm 2](#2-aracı-çalıştır)), bağlanma kutusu hazır dursun.

**Ekran paylaşımı açıksa şimdi durdur.** Anahtar ekranda açık yazıyla görünür.

1. Hesabının yanındaki **Generate token**'a bas, girişi tamamla.
2. Çıkan anahtarı kopyala.
3. Aracın ekranındaki **Instagram anahtarı** kutusuna yapıştır, **Hesabı bağla**'ya bas. Araç onu yalnız kendi klasöründeki `.env` dosyasında saklar.
4. Pencereyi kapat, sonra ekranını yeniden paylaşabilirsin.

Anahtarın süresi 1.3'teki ayarın önizlemesinde yazar; süresiz de olabilir. Süre dolarsa yenisini üret, araçta **Ayarlar → Instagram anahtarını değiştir** bölümüne yapıştır.

<sub>Kaynak: [Unified login anahtarı](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/authentication)</sub>

### Yapmana gerek olmayanlar

Aynı sayfada **webhook** ve **App Review** bölümleri de var; atla. Araç yorumlara kendisi düzenli baktığı için webhook istemez. Meta, yalnız kendi hesabına hizmet eden uygulamada incelemenin gerekmediğini yazıyor.

<sub>Kaynak: [genel bakış](https://developers.facebook.com/documentation/instagram-platform/overview) · [uygulama incelemesi](https://developers.facebook.com/documentation/instagram-platform/app-review)</sub>

> **Henüz kesin olmayan kısım.** Meta, yeni açılmış ve yayına alınmamış bir uygulamada, uygulamada görevi olmayan bir izleyiciye mesajın gidip gitmeyeceğini açıkça yazmıyor. Araç gerçek Instagram'da bir kişiyle çalıştı, ama bu herkeste çalışacağını göstermez ([nerede denendi](#nerede-denendi)). Bu yüzden kurulumdan sonra ikinci bir hesapla deneme yap ([bölüm 3](#3-deneme-yap-sonra-gerçeğe-geç)).

---

## 2. Aracı çalıştır

ZIP indirdiysen önce klasöre çıkar: Mac'te ZIP'e çift tıkla, Windows'ta sağ tıklayıp **Tümünü ayıkla**'yı seç. Klasörü kalıcı bir yere koy; anahtarın ve kayıtların onun içinde durur.

### Python kontrolü

Araç Python 3.9 ya da daha yenisini ister. Başka paket kurulmaz. Yoksa [python.org/downloads](https://www.python.org/downloads/) adresinden kur. **Windows'ta** kurulumun ilk ekranında **Add python.exe to PATH** kutusunu işaretle.

### Mac

1. `BASLA.command` dosyasına çift tıkla.
2. Mac dosyayı açmayı reddederse: **Sistem Ayarları → Gizlilik ve Güvenlik** ekranında aşağı in, **Yine de Aç**'a bas. Bunu yalnız dosyayı güvendiğin yerden indirdiysen yap.
3. "Çalıştırma izni yok" derse Terminal'i aç, `bash ` yaz (sonunda boşluk), dosyayı pencereye sürükle, Enter'a bas.

### Windows

1. `BASLA.bat` dosyasına çift tıkla. ZIP'in içinden çalıştırma.
2. "Windows bilgisayarınızı korudu" ekranı çıkarsa **Ek bilgi → Yine de çalıştır**. Bunu yalnız dosyayı güvendiğin yerden indirdiysen yap.

### Bağlan

1. Tarayıcıda `http://127.0.0.1:8870` açılır. Açılmazsa adresi elle yaz. Bu adres yalnız senin bilgisayarında çalışır.
2. [Adım 1.5](#15-anahtarı-al)'te kopyaladığın anahtarı **Instagram anahtarı** kutusuna yapıştır, **Hesabı bağla**'ya bas.
3. Üstte **Hesap bağlı** yazınca bağlantı tamam. Ekran adları gizli açılır; hesabının adını ve yazan kişileri görmek için **Adları göster**'e bas. Yayındaysan gizli bırak.

Siyah pencere (Terminal) açık kaldıkça araç çalışır. Kapatırsan ya da bilgisayar uykuya geçerse durur.

---

## 3. Deneme yap, sonra gerçeğe geç

Araç **deneme açık** ve **onay** kipinde başlar: Instagram'a hiçbir cevap ya da mesaj gitmez.

### Önce deneme

1. **Ayarlar**'dan anahtar kelimeni ve mesajlarını yaz. Bağlantını **ikinci mesaja** koy; ilk mesajda bağlantı kabul edilmez. İkinci mesaj hazır bir yer tutucuyla gelir; onu kendi metninle değiştirmeden deneme kapatılamaz.
2. İkinci bir Instagram hesabıyla kendi gönderine anahtar kelimeyi yaz. Aracın ilk açılışından önceki yorumlara ve kendi hesabının yorumlarına bakılmaz. Aracı 24 saatten kısa süre kapatırsan aradaki yorumlar açılınca işlenir.
3. **Yorumlara şimdi bak**'a bas ya da 2 dakika bekle. Yorum listede görünmeli.
4. Kişinin yanındaki **Mesaj gönder**'e bas. Deneme açık olduğu için gerçek mesaj gitmez, yalnız ne olacağını görürsün.

### Sonra tek gerçek mesaj

İkinci hesabın, Meta uygulamanda **görevi olmayan** bir hesap olsun; gerçek izleyicinin durumu budur.

1. **Deneme**'yi kapat, kip **Onayımla** kalsın.
2. Denediğin kişi yeniden onayına düşer. **Mesaj gönder**'e bas, ikinci hesaptan mesaja "evet" yaz.
3. Dört şeyi kontrol et:
   - [ ] Yorum listede göründü
   - [ ] Yorum cevabı, hesabından çıkış yapılmış bir tarayıcıda da görünüyor
   - [ ] İlk mesaj ulaştı (takip etmiyorsa **mesaj istekleri** klasörüne bak)
   - [ ] İkinci hesap "evet" yazınca ikinci mesaj geldi

Dördü de tamamsa istersen **Otomatik**'e geç. Biri olmadıysa otomatiğe geçme, [bölüm 5](#5-takılırsan)'e bak.

---

## 4. Bilmen gereken sınırlar

### Instagram'ın kuralları

| Kural | Ne demek |
|---|---|
| Yorum başına tek mesaj, 7 gün içinde | Daha eski yoruma özel mesaj gitmez |
| İkinci mesaj cevaba bağlı, cevaptan sonraki 24 saat içinde | Kişi cevap yazmazsa ikinci mesaj gitmez. Araç cevabı 7 gün bekler |
| Mesaj istekleri | Seni takip etmeyen kişide mesaj istekler klasörüne düşer, bildirim görmeyebilir |
| En çok 1000 bayt | ş, ğ, ı gibi Türkçe harfler 2, çoğu emoji 4 bayt sayılır |
| Canlı yayın yorumu | Özel mesaj yalnız yayın sürerken gider, yorum cevabı çalışmaz. Araç canlı yayın yorumlarına değil, gönderi yorumlarına bakar |

<sub>Kaynak: [özel cevap](https://developers.facebook.com/documentation/instagram-platform/private-replies) · [mesajlaşma](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/messaging-api) · [sınırlar](https://developers.facebook.com/documentation/instagram-platform/overview#rate-limiting)</sub>

### Hesabın kısıtlanabilir

Instagram otomatik mesaj atan hesapları, resmi sınırın çok altında bile kısıtlayabilir. Araç bu yüzden yavaş çalışır: iki kişi arasında 300 saniye, saatte en çok 12 kişi. Bu ayarlar riski azaltır, **kaldırmaz**. İlk günlerde hızı artırma. Araç sınır ya da izin hatası alırsa göndermeyi durdurur ve nedenini ekrana yazar.

### Nerede denendi

24 Aralık 2026'da bir Mac'te, Unified login anahtarıyla, gerçek Instagram'da **bir kişiyle** denendi. Yorum cevabı, ilk mesaj ve kişi cevap yazınca ikinci mesaj gitti. O kişinin Meta uygulamasında görevi olup olmadığı bilinmiyor; bu yüzden deneme, aracın her izleyicide çalıştığını kanıtlamaz.

### Kesin olmayanlar

- Yeni açılmış, yayına alınmamış uygulamada, görevi olmayan kişinin yorumunun listede görünüp görünmediği, ona mesajın gidip gitmediği ve yorum cevabını herkesin görüp görmediği. Meta bunu açıkça yazmıyor, bir sayfası incelemesiz uygulamanın canlı veriye erişemeyeceğini söylüyor.
- Deneme başarısız olursa uygulamayı yayına almanın yetip yetmediği. Meta yayın için doğrulanmış işletme istiyor.
- Yorum yapanın kullanıcı adının her zaman gelip gelmediği.

### Denenmemiş yerler

Windows başlatıcısı (`BASLA.bat`) gerçek bir Windows bilgisayarda henüz denenmedi. Linux için başlatıcı yok; `python3 otodm.py` komutu denenmedi.

---

## 5. Takılırsan

| Ne oldu | Ne yap |
|---|---|
| Hesap **Pending** (beklemede) görünüyor | Instagram'da davet bekliyor olabilir: [adım 1.4](#14-hesabını-davet-et)'teki yolla kabul et, Meta sayfasını yenile |
| **Generate token** hata veriyor | Hesabın herkese açık ve profesyonel mi bak, doğru hesapla giriş yaptığından emin ol, sayfayı yenileyip yeniden dene |
| **API setup with Unified login** görünmüyor | Uygulama bir işletmeye bağlı değildir. **App settings → Basic** bölümünden işletmeni bağla |
| Anahtar alındı ama hesap bulunamıyor | Başka geliştiriciler `business_management` iznini ekleyince çözmüş (resmi değil): uygulamaya **Facebook Login for Business** ürününü ekle, **Configurations → Edit** ile aynı ayara bu izni koy, yeni anahtar al. Yalnız bu sorun çıkarsa yap |
| Create App uygulama sınırı uyarısı veriyor | Kullanmadığın eski uygulamaları kaldır |
| Araç anahtarı kabul etmiyor | Anahtarın tamamını, başında ve sonunda boşluk olmadan kopyala. Olmazsa yenisini üret |
| Deneme kapanmıyor | İkinci mesajda hâlâ yer tutucu duruyor. **Ayarlar**'dan kendi mesajını ve bağlantını yaz, kaydet |
| Yorum listede yok | Yorum aracın ilk açılışından sonra mı yazıldı, araç 24 saatten uzun kapalı mı kaldı, yorum son 500 gönderiden birinde mi, kendi hesabından mı yazıldı, bak |
| Yorum var, mesaj gitmiyor | **Deneme** kapalı mı, kip **Durdur**'da mı, bak. Sonra adım 1.1'deki **Mesajlara erişime izin ver** ayarını kontrol et |
| Mesaj gitti, kişi görmüyor | Mesaj istekleri klasörüne baksın |
| "Belirsiz" hatası | Instagram'dan net cevap gelmedi. Aynı kişiye iki kez gitmesin diye araç yeniden denemez; sohbete kendin bak |
| Anahtarın görüldü ya da sızdı | İşletme ayarlarında uygulamayı işletmenden kaldır; anahtar çalışmaz olur. Sonra yeniden bağlan |

<sub>Türkçe menü adları telefonunda farklı olabilir.</sub>

`.env` dosyasını ve `veri` klasörünü kimseyle paylaşma: içlerinde anahtarın ve sana yazan kişilerin kaydı var. Başkasına verirken temiz indirilmiş kopyayı ver.
