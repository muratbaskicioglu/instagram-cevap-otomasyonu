# Instagram Cevap Otomasyonu

Gönderinin altına belirlediğin kelimeyi yazan kişiye yorumdan kısa bir cevap verir ve özel mesaj atar. Kişi mesaja cevap yazınca bağlantının olduğu ikinci mesajı da kendisi gönderir. Kimin yazdığını, kime mesaj gittiğini tek ekranda görürsün.

![Aracın ekranı: kelimeyi yazanlar, onay bekleyenler ve mesaj gidenler (örnek veri)](gorsel/ekran.png)

<sub>Ekrandaki kişiler örnektir.</sub>

Ücretsizdir. Kendi bilgisayarında, kendi Instagram hesabınla ve kendi anahtarınla çalışır; sunucu ya da aylık ücret gerekmez.

## Gerekenler

- Mac ya da Windows bilgisayar ve [Python](https://www.python.org/downloads/) 3.9 ya da daha yenisi
- Profesyonel (işletme ya da içerik üreticisi) ve herkese açık bir Instagram hesabı
- Bir işletmeye bağlı Meta uygulaması. Nasıl açılacağı [KURULUM.md](KURULUM.md#12-metada-uygulama-aç) içinde adım adım yazıyor, kod yazmıyorsun

## Başla

1. **İndir.** Bu sayfanın üstündeki yeşil **Code** düğmesine, sonra **Download ZIP**'e bas. İnen ZIP'i klasöre çıkar; ZIP'in içinden çalıştırma.
2. **Aç.** Mac'te `BASLA.command`, Windows'ta `BASLA.bat` dosyasına çift tıkla. Ekran tarayıcında açılır. Bilgisayarın dosyayı engellerse [çözümü burada](KURULUM.md#2-aracı-çalıştır).
3. **Bağla ve dene.** [KURULUM.md](KURULUM.md) ile Instagram hesabını bağla, **Ayarlar**'dan kelimeni ve mesajlarını yaz, önce deneme yap.

Kurulumda yapay zeka yardımı istersen klasörü Claude Code gibi bir araçta aç ve şunu yaz: "AGENTS.md dosyasını oku, kurulumda bana adım adım yardım et." Erişim anahtarını sohbete yapıştırma; yalnız aracın ekranındaki kutuya gir.

## Nasıl çalışır

1. Son 500 gönderinin yorumlarına 2 dakikada bir bakar. İlk açılıştan önceki yorumlara bakmaz. Aracı 24 saatten kısa süre kapatırsan aradaki yorumları açılınca işler.
2. Yorum yalnız kelimeden oluşuyorsa ya da yanında "gönder", "lütfen" gibi bir istek varsa eşleşir. Kelime başka bir cümlenin içinde geçiyorsa karar her zaman sana kalır.
3. Önce yoruma cevap verir, sonra ilk mesajı atar.
4. Kişi cevap yazarsa ikinci mesaj gider. Bağlantını ikinci mesaja koy; ilk mesajda bağlantı kabul edilmez.

## Güvenli başlar

| Ayar | Başlangıç |
|---|---|
| Deneme | Açık: Instagram'a hiçbir cevap ya da mesaj gitmez |
| Kip | Onayımla: sen onaylamadan kimseye mesaj gitmez |
| İkinci mesaj | Yer tutucu: kendi bağlantını yazmadan deneme kapanmaz |
| Mesaj aralığı | 5 dakika (en az 2) |
| Saatlik sınır | 12 kişi |
| Adlar | Gizli: ekranını paylaşırken kişiler görünmez |

## Sınırlar

- **Hesabın kısıtlanabilir.** Instagram otomatik mesaj atan hesapları kısıtlayabilir. Düşük hız riski azaltır, kaldırmaz.
- **Herkese gideceği kesin değil.** Araç 24 Aralık 2026'da Mac'te, gerçek Instagram'da bir kişiyle denendi: yorum cevabı, ilk mesaj ve ikinci mesaj gitti. Meta, yeni açılmış uygulamayla her izleyiciye mesaj gidip gitmediğini açıkça yazmıyor. Önce ikinci bir hesapla kendin dene.
- **Windows'ta henüz denenmedi.** Linux için başlatıcı yok.
- Bilgisayar açık ve araç çalışır durumda olmalı. Uyku kipinde yorumlara bakılmaz.
- Seni takip etmeyen kişide mesaj **istekler** klasörüne düşer.
- Kişi cevap yazmazsa ikinci mesaj gitmez. Araç cevabı 7 gün bekler; ikinci mesaj, cevaptan sonraki 24 saat içinde gidebilir. Canlı yayın yorumlarına bakılmaz.

Ayrıntı: [KURULUM.md, bölüm 4](KURULUM.md#4-bilmen-gereken-sınırlar). Bir şey çalışmazsa: [bölüm 5](KURULUM.md#5-takılırsan).

## Gizlilik

Anahtarın `.env` dosyasında, yazan kişilerin kaydı `veri` klasöründe, yalnız senin bilgisayarında durur. İkisini de kimseyle paylaşma.

## Lisans

[MIT](LICENSE). Bu araç Meta ya da Instagram tarafından yapılmadı ve onaylanmadı.
