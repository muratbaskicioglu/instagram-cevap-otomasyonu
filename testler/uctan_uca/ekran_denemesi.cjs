// Aracı gerçek süreç + gerçek tıklamayla dener; Instagram sahtedir, tarayıcı ekransızdır.
// Koşum: node testler/uctan_uca/ekran_denemesi.cjs   (playwright gerekir; yolu PLAYWRIGHT ile verilebilir)
// Çalışan araca dokunmaz: iki sunucu da o an boş olan kapılarda, veri geçici klasörde.
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const net = require('net');
const os = require('os');
const path = require('path');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');

const KOK = path.resolve(__dirname, '../..');
let ARAC, IG, aracKapisi, igKapisi;
const ANAHTAR = process.env.OTODM_TEST_ANAHTAR || 'IGSAHTE-ANAHTAR-123456';
const KANIT = process.env.KANIT || fs.mkdtempSync(path.join(os.tmpdir(), 'otodm-kanit-'));
const veri = fs.mkdtempSync(path.join(os.tmpdir(), 'otodm-e2e-'));
const PY = process.env.PYTHON || 'python3';

const surecler = new Set();
let gunluk = '', arac, tarayici, kalan = 0;
const bekle = (ms) => new Promise((c) => setTimeout(c, ms));

const bosKapi = () => new Promise((c, hata) => {
  const s = net.createServer().once('error', hata);
  s.listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => c(port)); });
});

function baslat(argumanlar, ek = {}) {
  const s = spawn(PY, argumanlar, { cwd: KOK, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1', ...ek } });
  surecler.add(s);
  s.on('exit', () => surecler.delete(s));
  return s;
}
async function kadar(is, ms = 12000) {
  const son = Date.now() + ms;
  for (;;) {
    try { const v = await is(); if (v) return v; } catch (e) { /* henüz hazır değil */ }
    if (Date.now() > son) return null;
    await bekle(100);
  }
}
async function aracAc() {
  arac = baslat(['otodm.py'], {
    OTODM_KLASOR: veri, OTODM_PORT: String(aracKapisi), OTODM_API_KOK: IG + '/v27.0',
    OTODM_TEST_TARAMA_SN: '1', OTODM_TEST_ARALIK_SN: '0.5', OTODM_TEST_ZAMAN_ASIMI_SN: '0.8',
  });
  for (const a of [arac.stdout, arac.stderr]) a.on('data', (d) => { gunluk += d; });
  if (!await kadar(async () => (await fetch(ARAC + '/api/durum')).ok)) throw new Error('araç açılmadı');
}
function aracKapat(sinyal) {
  return new Promise((c) => { arac.once('exit', c); arac.kill(sinyal); });
}
const al = async (yol) => (await fetch(ARAC + yol)).json();
const ig = (yol, g) => fetch(IG + yol, { method: 'POST', body: JSON.stringify(g) }).then((c) => c.json());
const yorumNo = {};
const yorum = async (ad, metin) => { const { id } = await ig('/_yorum', { ad, metin }); (yorumNo[ad] ||= []).push(id); };
const giden = async () => (await (await fetch(IG + '/_giden')).json()).giden;
const kisi = async (ad) => (await al('/api/kisiler')).kisiler.find((k) => k.kullanici === ad);
const say = async () => {
  const g = await giden();
  const n = (uc) => g.filter((x) => x.uc === uc).length;
  return `${n('replies')}/${n('ilk')}/${n('ikinci')}`; // yorum cevabı / ilk mesaj / ikinci mesaj
};
const kisiyeIlk = async (ad) => (await giden()).filter((g) => g.uc === 'ilk' && yorumNo[ad].includes(g.alici.comment_id)).length;

function sonuc(ad, beklenen, gercek) {
  const tamam = String(beklenen) === String(gercek);
  if (!tamam) kalan += 1;
  console.log(`${tamam ? 'GEÇTİ' : 'KALDI'} | ${ad} | beklenen ${beklenen} | gerçekleşen ${gercek}`);
}

(async () => {
  [aracKapisi, igKapisi] = [await bosKapi(), await bosKapi()];
  ARAC = 'http://127.0.0.1:' + aracKapisi;
  IG = 'http://127.0.0.1:' + igKapisi;
  const sahte = baslat(['testler/sahte_instagram.py', String(igKapisi)]);
  sahte.stderr.on('data', (d) => process.stdout.write('sahte: ' + d));
  if (!await kadar(async () => (await fetch(IG + '/_giden')).ok)) throw new Error('sahte sunucu açılmadı');
  await aracAc();

  tarayici = await chromium.launch({ headless: true });
  const baglam = await tarayici.newContext({ viewport: { width: 1280, height: 900 }, locale: 'tr-TR' });
  const s = await baglam.newPage();
  const disari = [], konsol = [];
  s.on('request', (r) => { if (!r.url().startsWith(ARAC) && !r.url().startsWith('data:')) disari.push(r.url()); });
  s.on('console', (m) => { if (m.type() === 'error') konsol.push(m.text()); });
  s.on('pageerror', (e) => konsol.push(String(e)));
  const kare = (ad) => s.screenshot({ path: path.join(KANIT, ad + '.png'), fullPage: true });
  const goster = async (acik) => {
    const yazi = acik ? 'Adları göster' : 'Adları gizle';
    const d = s.getByRole('button', { name: yazi });
    if (await d.count()) await d.click();
  };
  const satir = (ad) => s.locator('li.kisi', { hasText: '@' + ad });
  const kip = async (yazi, onay = true) => {
    await s.locator('#kip button', { hasText: yazi }).click();
    if (yazi === 'Otomatik') await s.locator(onay ? '#soru-evet' : '#soru-hayir').click();
    await bekle(400);
  };
  const deneme = async (onay = true) => {
    const acikti = await s.locator('#deneme').getAttribute('aria-checked') === 'true';
    await s.locator('#deneme').click();
    if (acikti) await s.locator(onay ? '#soru-evet' : '#soru-hayir').click();
    await bekle(400);
  };
  const durumBekle = (ad, d) => kadar(async () => (await kisi(ad))?.durum === d);

  // --- Bağlanma
  await s.goto(ARAC);
  await s.locator('#anahtar').fill('YANLIS-ANAHTAR-000');
  await s.getByRole('button', { name: 'Hesabı bağla' }).click();
  await kadar(async () => (await s.locator('#anahtar-hata').textContent()).length > 5);
  sonuc('Yanlış anahtar bağlanmaz', false, (await al('/api/durum')).bagli);
  sonuc('Yanlış anahtar kaydedilmez', false, fs.existsSync(path.join(veri, '.env')));
  await s.locator('#anahtar').fill(ANAHTAR);
  await s.getByRole('button', { name: 'Hesabı bağla' }).click();
  await s.locator('#kumanda').waitFor({ state: 'visible' });
  const d0 = await al('/api/durum');
  sonuc('Bağlanınca varsayılan: onay + deneme açık', 'true onay true', `${d0.bagli} ${d0.kip} ${d0.deneme}`);
  sonuc('.env izni', '600', (fs.statSync(path.join(veri, '.env')).mode & 0o777).toString(8));
  sonuc('Bağlandıktan sonra sayfada anahtar yok', false, (await s.content()).includes(ANAHTAR));

  // --- 1. Deneme açık
  await yorum('ayse.ornek', 'OTODM');
  await durumBekle('ayse.ornek', 'bekliyor');
  await goster(true);
  await satir('ayse.ornek').waitFor();
  await kare('01-deneme-onay-bekliyor');
  await satir('ayse.ornek').getByRole('button', { name: 'Mesaj gönder' }).click();
  await durumBekle('ayse.ornek', 'gonderildi');
  sonuc('Deneme + onay: gönder basıldı (cevap/ilk/ikinci)', '0/0/0', await say());
  await kip('Otomatik', false);
  sonuc('Otomatik sorusunda Vazgeç kipi değiştirmez', 'onay', (await al('/api/durum')).kip);
  await kip('Otomatik');
  await yorum('burak.ornek', 'otodm lütfen');
  await durumBekle('burak.ornek', 'gonderildi');
  await bekle(1500);
  sonuc('Deneme + otomatik', '0/0/0', await say());
  await kadar(async () => (await satir('burak.ornek').textContent()).includes('Denendi'));
  await kare('02-deneme-otomatik');

  // --- 2. Gerçek + onay
  await kip('Onayımla');
  await s.locator('#deneme').dblclick();
  await s.locator('#soru[open]').waitFor();
  const neden = await s.locator('#soru-metni').textContent();
  sonuc('Yer tutucu dururken: neden ve Ayarlar yolu yazar', true,
    ['Buraya kendi bağlantını yaz', 'Ayarlar', 'İkinci mesaj'].every((p) => neden.includes(p)));
  await kare('02b-once-baglantini-yaz');
  await s.locator('#soru-evet').click();
  await s.locator('#a-ikinci').waitFor();
  sonuc('Ayarları aç: imleç İkinci mesaj kutusunda', 'a-ikinci', await s.evaluate(() => document.activeElement.id));
  const red = await fetch(ARAC + '/api/deneme', { method: 'POST', body: '{"acik":false}' });
  sonuc('Yer tutucu dururken motor da denemeyi kapatmaz', '409 true', `${red.status} ${(await al('/api/durum')).deneme}`);
  await s.locator('#a-ikinci').fill('Teşekkürler! Bağlantı: https://ornek.com/rehber');
  await s.getByRole('button', { name: 'Ayarları kaydet' }).click();
  await s.locator('#ayarlar').waitFor({ state: 'hidden' });
  await deneme(false);
  sonuc('Deneme sorusunda Vazgeç denemeyi kapatmaz', true, (await al('/api/durum')).deneme);
  await deneme();
  await bekle(3000);
  sonuc('Deneme kapandı, onay kipi: onaysız istek yok', '0/0/0', await say());
  sonuc('Denenenler yeniden onay bekliyor', 'bekliyor bekliyor', `${(await kisi('ayse.ornek')).durum} ${(await kisi('burak.ornek')).durum}`);
  // aynı düğmeye çift basma + ikinci sekmeden aynı anda basma
  const s2 = await baglam.newPage();
  await s2.goto(ARAC);
  await s2.getByRole('button', { name: 'Adları göster' }).click();
  const dugme = (p) => p.locator('li.kisi', { hasText: '@ayse.ornek' }).getByRole('button', { name: 'Mesaj gönder' });
  await dugme(s2).waitFor();
  await dugme(s).waitFor();
  await Promise.all([dugme(s).dblclick({ noWaitAfter: true }).catch(() => {}), dugme(s2).click({ timeout: 2000 }).catch(() => {})]);
  await durumBekle('ayse.ornek', 'gonderildi');
  await bekle(1500);
  await s2.close();
  sonuc('Onay: 1 kişi, çift basma ve iki sekme', '1/1/0', await say());
  sonuc('Onaylanmayana giden ilk mesaj', 0, await kisiyeIlk('burak.ornek'));
  await kadar(async () => (await satir('ayse.ornek').textContent()).includes('İlk mesaj gitti'));
  await kare('03-gercek-onay');
  await satir('burak.ornek').getByRole('button', { name: 'Atla' }).click();
  await durumBekle('burak.ornek', 'atlandi');

  // --- 3. Gerçek + otomatik
  await yorum('cem.ornek', 'OTODM');
  await durumBekle('cem.ornek', 'bekliyor');
  await kip('Otomatik');
  await yorum('derya.ornek', 'OTODM');
  await durumBekle('derya.ornek', 'gonderildi');
  await yorum('emre.ornek', 'OTODM kötü bir fikir bence');
  await yorum('burak.ornek', 'OTODM');
  await yorum('derya.ornek', 'OTODM lütfen');
  await yorum('ornek.hesap', 'OTODM');
  await durumBekle('emre.ornek', 'bekliyor');
  await bekle(2500);
  sonuc('Otomatik: yalnız yeni ve açık isteyen 1 kişi', '2/2/0', await say());
  sonuc('Otomatikten önce bekleyen kendiliğinden gitmez', 0, await kisiyeIlk('cem.ornek'));
  sonuc('Kelimeyi başka cümlede kullanana gitmez', 0, await kisiyeIlk('emre.ornek'));
  sonuc('Atlanan kişi yeniden yazınca gitmez', 0, await kisiyeIlk('burak.ornek'));
  sonuc('Aynı kişi iki kez yazdı', 1, await kisiyeIlk('derya.ornek'));
  sonuc('Kendi yorumumuz listeye girmez', undefined, (await kisi('ornek.hesap'))?.durum);
  await kare('04-gercek-otomatik');

  // --- 4. Durdur
  await kip('Durdur');
  await yorum('fatma.ornek', 'OTODM');
  await bekle(3000);
  await s.locator('#tara-dugmesi').click();
  await durumBekle('fatma.ornek', 'bekliyor');
  await satir('fatma.ornek').getByRole('button', { name: 'Mesaj gönder' }).click();
  await durumBekle('fatma.ornek', 'sirada');
  await ig('/_cevap', { ad: 'derya.ornek' });
  await bekle(2500);
  sonuc('Durdur: yorum + elle bakma + onay + kişi cevabı', '2/2/0', await say());
  await kare('05-durdur');
  await kip('Onayımla');
  await durumBekle('fatma.ornek', 'gonderildi');
  await durumBekle('derya.ornek', 'link_gitti');
  sonuc('Yeniden başlayınca onaylı 1 kişi + cevap yazana 1 ikinci', '3/3/1', await say());

  // --- 5. İkinci mesaj bir kez
  await ig('/_cevap', { ad: 'derya.ornek' });
  await bekle(2500);
  sonuc('Kişi bir daha yazınca ikinci mesaj tekrarlanmaz', '3/3/1', await say());

  // --- 6. Kapat aç
  await aracKapat('SIGTERM');
  await aracAc();
  for (const ad of ['ayse.ornek', 'derya.ornek', 'fatma.ornek']) await yorum(ad, 'OTODM');
  await ig('/_cevap', { ad: 'derya.ornek' });
  await kadar(async () => !(await s.locator('#kopuk').isVisible()));
  await kip('Otomatik');
  await bekle(3000);
  sonuc('Kapat aç: aynı kişilere yeni mesaj yok', '3/3/1', await say());

  // --- 7. Gönderim ortasında ölüm
  await ig('/_hata', { uc: 'ilk', tur: 'asim', kez: 1 });
  await yorum('gizem.ornek', 'OTODM');
  await kadar(async () => (await kisiyeIlk('gizem.ornek')) === 1);
  await aracKapat('SIGKILL');
  await aracAc();
  await yorum('gizem.ornek', 'OTODM');
  await bekle(3500);
  sonuc('Gönderirken öldü, yeniden açıldı: tekrar yok', 1, await kisiyeIlk('gizem.ornek'));
  sonuc('Bu kişi belirsiz olarak işaretli', true, /belirsiz/i.test((await kisi('gizem.ornek')).hata));
  await kadar(async () => (await satir('gizem.ornek').textContent()).includes('Belirsiz'));
  sonuc('Belirsizde "Yeniden gönder" düğmesi yok', 0, await satir('gizem.ornek').getByRole('button').count());

  // --- 8. Zaman aşımı ve sınır hatası
  await ig('/_hata', { uc: 'ilk', tur: 'asim', kez: 1 });
  await yorum('hakan.ornek', 'OTODM');
  await durumBekle('hakan.ornek', 'hata');
  await bekle(2500);
  sonuc('Zaman aşımı: ikinci istek yok', 1, await kisiyeIlk('hakan.ornek'));
  await ig('/_hata', { uc: 'ilk', tur: 'oran', kez: 1 });
  await yorum('irem.ornek', 'OTODM');
  await yorum('kaan.ornek', 'OTODM');
  await kadar(async () => (await al('/api/durum')).kip === 'durduruldu');
  const once = await say();
  await bekle(2500);
  sonuc('Sınır hatası: gönderim durur, istek artmaz', once, await say());
  await s.locator('#son-hata').waitFor({ state: 'visible' });
  await kare('06-sinir-hatasi');

  // --- 9. Gizlilik
  await goster(false);
  await bekle(300);
  const maskeli = await s.content();
  const adlar = Object.keys(yorumNo);
  sonuc('Maske açıkken sayfa kaynağında kişi/hesap adı', '', adlar.filter((a) => maskeli.includes(a)).join(','));
  await kare('07-maskeli');
  await goster(true);
  await s.reload();
  await s.locator('li.kisi').first().waitFor();
  sonuc('Yenileyince maske kendiliğinden açık', 'Yayın maskesi açık', await s.locator('#maske-hali').textContent());
  await s.setViewportSize({ width: 390, height: 844 });
  sonuc('Dar ekranda yana taşma', false, await s.evaluate(() => document.documentElement.scrollWidth > innerWidth));
  await kare('08-dar-ekran');
  const cevaplar = JSON.stringify([await al('/api/durum'), await al('/api/kisiler'), await al('/api/ayarlar')]);
  sonuc('API cevaplarında anahtar', false, cevaplar.includes(ANAHTAR));
  sonuc('Günlükte anahtar', false, gunluk.includes(ANAHTAR) || gunluk.includes('YANLIS-ANAHTAR'));
  sonuc('Günlükte kişi adı', '', adlar.filter((a) => gunluk.includes(a)).join(','));
  sonuc('Günlükte kullanıcı klasörü yolu', false, gunluk.includes(os.homedir()) || gunluk.includes(veri));
  sonuc('Ekranın dışarıya attığı istek', 0, disari.length);
  const kok = await fetch(ARAC + '/api/deneme', { method: 'POST', headers: { Origin: 'https://kotu.example' }, body: '{"acik":false}' });
  sonuc('Yabancı siteden gelen istek', 403, kok.status);
  sonuc('Sunucudan .env istenince', 404, (await fetch(ARAC + '/%2e%2e/.env')).status);
  const beklenmeyen = konsol.filter((k) => !/Failed to load resource|ERR_CONNECTION/.test(k));
  sonuc('Ekranda beklenmeyen kod hatası', 0, beklenmeyen.length);
  console.log('--- araç günlüğü\n' + gunluk);
})().catch((e) => { kalan += 1; console.log('KALDI | betik yarıda kaldı |', e.stack); console.log(gunluk); })
  .finally(async () => {
    if (tarayici) await tarayici.close();
    for (const s of surecler) s.kill('SIGKILL');
    fs.rmSync(veri, { recursive: true, force: true });
    console.log(`Kalan: ${kalan} · kareler: ${KANIT}`);
    process.exitCode = kalan ? 1 : 0;
  });
