/* Örnek veri: yalnız adreste ?ornek=1 varken çalışır, motora hiç istek atmaz.
   Bütün kişiler uydurmadır. Hâller: &hal=bos | yukleniyor | baglidegil | hata | kopuk */
(function () {
  'use strict';
  const soru = new URLSearchParams(location.search);
  if (soru.get('ornek') !== '1') return;
  const hal = soru.get('hal') || '';

  const once = (dk) => new Date(Date.now() - dk * 60000).toISOString();
  const simdi = () => new Date().toISOString();
  const GONDERI = ['Örnek gönderi', 'Örnek video'];

  let sira = 0;
  const kisi = (kullanici, yorum, dk, durum, ek) => ({
    id: 'ornek-' + (++sira), kullanici, yorum, yorum_zamani: once(dk),
    gonderi: GONDERI[sira % 2], gonderi_link: 'https://www.instagram.com/',
    durum, yorum_cevabi: null, ilk_mesaj_zamani: null, ikinci_mesaj_zamani: null, hata: null,
    deneme: false, eslesme: /mu,|ne demek/.test(yorum) ? 'gecer' : 'tam', ...ek,
  });

  let kisiler = [
    kisi('ornek.deniz', 'OTODM', 2, 'bekliyor'),
    kisi('ornek_kaan', 'otodm lütfen 🙏', 5, 'bekliyor'),
    kisi('ornek.zeytin', 'Otodm yazınca gerçekten geliyor mu, yoksa sonradan ücret mi istiyorsunuz? Geçen ay başka bir yerde denedim, hiç mesaj gelmemişti.', 9, 'bekliyor'),
    kisi('ornek.bulut', 'oto dm', 14, 'sirada'),
    kisi('ornek_mavi', 'OTODM istiyorum', 21, 'gonderildi', { yorum_cevabi: 'Mesaj attım 🚀', ilk_mesaj_zamani: once(17) }),
    kisi('ornek.poyraz', 'otodm', 34, 'cevap_yazdi', { yorum_cevabi: 'DM kutuna bak 👀', ilk_mesaj_zamani: once(29) }),
    kisi('ornek.cinar_uzun_kullanici_adi', 'Otodm atar mısın', 48, 'link_gitti', { yorum_cevabi: 'Mesaj attım 🚀', ilk_mesaj_zamani: once(41), ikinci_mesaj_zamani: once(36) }),
    kisi('ornek_nehir', 'OTODM!!!', 63, 'link_gitti', { yorum_cevabi: 'Yolladım, mesaj isteklerine de bak 🙌', ilk_mesaj_zamani: once(55), ikinci_mesaj_zamani: once(52) }),
    kisi('ornek.tuna', 'otodm ne demek', 77, 'atlandi'),
  ];

  let ayar = {
    kelime: 'OTODM',
    yorum_cevaplari: ['Mesaj attım 🚀', 'DM kutuna bak 👀', 'Yolladım, mesaj isteklerine de bak 🙌'],
    ilk_mesaj: 'Selam! Yorumunu gördüm 👋 Bağlantıyı istiyorsan bana "evet" yaz, göndereyim.',
    ikinci_mesaj: 'Teşekkürler 🎉 İşte bağlantı: Buraya kendi bağlantını yaz',
    aralik_sn: 300, saatlik_sinir: 12,
  };
  const d = { bagli: true, hesap: 'ornek.hesap', kip: 'onay', deneme: true, son_tarama: once(1), son_hata: null };

  if (hal === 'bos') kisiler = [];
  if (hal === 'baglidegil') { kisiler = []; d.bagli = false; d.hesap = null; d.son_tarama = null; }
  if (hal === 'hata') {
    d.kip = 'durduruldu';
    d.son_hata = { zaman: once(3), mesaj: 'Instagram gönderimi sınırladı, bu yüzden gönderim durdu. Bir saat bekleyip yeniden aç.' };
    kisiler.push(kisi('ornek.yosun', 'OTODM', 6, 'hata', { hata: "@ornek.yosun için istek cevapsız kaldı. Mesajın gidip gitmediği belirsiz, yeniden gönderilmedi." }));
    kisiler.push(kisi('ornek.kiraz', 'otodm', 7, 'hata', { hata: "Bu kişi şu anda mesaj alamıyor." }));
  }

  const gitti = ['gonderildi', 'cevap_yazdi', 'link_gitti'];
  const say = (durumlar) => kisiler.filter((k) => !k.deneme && durumlar.includes(k.durum)).length;
  const hataFirlat = (mesaj) => { const e = new Error(mesaj); e.sunucu = true; throw e; };

  function sirayaAl(idler) {
    kisiler.forEach((k) => {
      if (!idler.includes(k.id) || !['bekliyor', 'hata'].includes(k.durum)) return;
      k.hata = null;
      k.durum = 'sirada';
      setTimeout(() => {
        if (d.kip === 'durduruldu' || k.durum !== 'sirada') return;
        Object.assign(k, { durum: 'gonderildi', deneme: d.deneme, yorum_cevabi: ayar.yorum_cevaplari[0], ilk_mesaj_zamani: simdi() });
      }, 4000);
    });
  }

  const uclar = {
    'GET /api/durum': () => ({
      ...d,
      sonraki_tarama: d.son_tarama && new Date(Date.parse(d.son_tarama) + 120000).toISOString(),
      sayac: { yazan: kisiler.length, bekleyen: say(['bekliyor']), gonderilen: say(gitti), cevap_yazan: say(['cevap_yazdi', 'link_gitti']), hata: say(['hata']) },
    }),
    'GET /api/kisiler': () => ({ kisiler }),
    'GET /api/ayarlar': () => ayar,
    'POST /api/ayarlar': (g) => (ayar = { ...ayar, ...g }),
    'POST /api/baglan': (g) => {
      if (!g.anahtar || g.anahtar.length < 8) hataFirlat('Instagram bu anahtarı kabul etmedi. Meta panelinden yeni anahtar üretip yeniden dene.');
      Object.assign(d, { bagli: true, hesap: 'ornek.hesap', son_tarama: simdi() });
      return { bagli: true, hesap: d.hesap };
    },
    'POST /api/tara': () => { d.son_tarama = simdi(); return {}; },
    'POST /api/onayla': (g) => { sirayaAl(g.idler === 'tumu' ? kisiler.map((k) => k.id) : g.idler); return {}; },
    'POST /api/atla': (g) => { kisiler.find((k) => k.id === g.id).durum = 'atlandi'; return {}; },
    'POST /api/kip': (g) => { d.kip = g.kip; if (g.kip !== 'durduruldu') d.son_hata = null; return {}; },
    'POST /api/deneme': (g) => {
      if (!g.acik) kisiler.filter((k) => k.deneme || k.durum === 'sirada').forEach((k) => Object.assign(k, { durum: 'bekliyor', deneme: false, yorum_cevabi: null, ilk_mesaj_zamani: null }));
      d.deneme = g.acik; return {}; },
  };

  window.ORNEK_ISTEK = async (yontem, yol, govde) => {
    if (hal === 'yukleniyor') return new Promise(() => {});
    await new Promise((r) => setTimeout(r, 150));
    if (hal === 'kopuk') throw new TypeError('kopuk');
    return JSON.parse(JSON.stringify(uclar[yontem + ' ' + yol](govde || {})));
  };
})();
