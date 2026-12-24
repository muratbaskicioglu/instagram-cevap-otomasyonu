(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const YENILE_MS = 4000;
  const SAYFA = 50;

  /* ---------- Durum ---------- */
  const D = {
    maske: true,          // Her açılışta kapalı adlarla başlar, bilerek saklanmaz.
    durum: null, kisiler: null, ayar: null,
    kopuk: false, suzgec: 'yazan', gosterilen: SAYFA,
    kapatilanHata: null, islemde: new Set(), nesil: 0,
  };

  const DURUMLAR = {
    bekliyor: 'Onayını bekliyor',
    sirada: 'Sırada',
    gonderildi: 'İlk mesaj gitti',
    cevap_yazdi: 'Cevap yazdı',
    link_gitti: 'İkinci mesaj da gitti',
    atlandi: 'Atlandı',
    hata: 'Sorun çıktı',
  };
  const SUZGECLER = [
    { ad: 'yazan', yazi: 'Yazan', tut: () => true, bos: 'Henüz kimse yazmadı.' },
    { ad: 'bekleyen', yazi: 'Bekleyen', tut: (k) => k.durum === 'bekliyor', bos: 'Onayını bekleyen kimse yok.' },
    { ad: 'gonderilen', yazi: 'Mesaj giden', tut: (k) => !k.deneme && (!!k.ilk_mesaj_zamani || ['gonderildi', 'cevap_yazdi', 'link_gitti'].includes(k.durum)), bos: 'Henüz kimseye mesaj gitmedi.' },
    { ad: 'cevap_yazan', yazi: 'Cevap yazan', tut: (k) => !k.deneme && ['cevap_yazdi', 'link_gitti'].includes(k.durum), bos: 'Mesaja cevap yazan henüz yok.' },
    { ad: 'hata', yazi: 'Sorun çıkan', tut: (k) => k.durum === 'hata', bos: 'Sorun çıkan kimse yok.' },
  ];

  /* ---------- Yardımcılar ---------- */
  // Metin her zaman düğüm olarak eklenir; yorumdan gelen HTML çalışmaz.
  function h(etiket, ozellik, ...cocuklar) {
    const el = document.createElement(etiket);
    for (const [ad, deger] of Object.entries(ozellik || {})) {
      if (deger === null || deger === undefined || deger === false) continue;
      if (ad.startsWith('on')) el.addEventListener(ad.slice(2), deger);
      else if (ad === 'sinif') el.className = deger;
      else if (ad === 'deger') el.value = deger;
      else el.setAttribute(ad, deger === true ? '' : deger);
    }
    el.append(...cocuklar.flat().filter((c) => c !== null && c !== undefined && c !== false));
    return el;
  }

  function saat(iso) {
    const t = new Date(iso);
    if (!iso || isNaN(t)) return '';
    const s = t.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });
    if (t.toDateString() === new Date().toDateString()) return s;
    return t.toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' }) + ' ' + s;
  }

  const sade = (m) => String(m || '').toLocaleLowerCase('tr-TR').replace(/ı/g, 'i').normalize('NFD').replace(/[^\p{L}\p{N}]/gu, '');

  /* ---------- Yayın maskesi: metin sayfaya yazılmadan önce değişir ---------- */
  const numaralar = new Map();
  function numaraVer(kisiler) {
    [...kisiler].sort((a, b) => String(a.yorum_zamani).localeCompare(String(b.yorum_zamani)))
      .forEach((k) => { if (!numaralar.has(k.id)) numaralar.set(k.id, numaralar.size + 1); });
  }
  const takma = (k) => 'İzleyici ' + numaralar.get(k.id);
  const adsiz = (k) => (k.adsiz === undefined ? !k.kullanici : k.adsiz);
  const topluGider = (k) => k.durum === 'bekliyor' && !adsiz(k); // adsız iki yorum aynı kişi olabilir
  const gorunenAd = (k) => (D.maske ? takma(k) : k.kullanici ? '@' + k.kullanici : 'Adı gelmedi');

  function gorunenYorum(k) {
    if (!D.maske) return k.yorum || '(boş yorum)';
    if (k.eslesme === 'gecer') return 'Kelime başka bir cümlenin içinde geçiyor';
    if (k.eslesme === 'tam') return 'Kelimeyi yazıp istemiş';
    const kelime = D.ayar && D.ayar.kelime;
    if (!kelime) return 'Yorum gizli';
    return sade(k.yorum) === sade(kelime) ? 'Yalnız kelimeyi yazmış' : 'Kelimenin yanında başka söz de var';
  }

  // Hata cümleleri motordan gelir; içinde ad geçebilir.
  function temizle(metin) {
    let m = String(metin || '');
    if (!D.maske) return m;
    const gizlenecek = (D.kisiler || []).flatMap((k) => [[k.yorum, 'yorum'], [k.kullanici, takma(k)]]);
    if (D.durum && D.durum.hesap) gizlenecek.push([D.durum.hesap, 'hesabın']);
    gizlenecek.filter(([ara]) => ara && ara.length > 2 && sade(ara) !== sade(D.ayar && D.ayar.kelime))
      .sort((a, b) => b[0].length - a[0].length)
      .forEach(([ara, yerine]) => {
        m = m.replace(new RegExp('@?' + ara.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'giu'), () => yerine);
      });
    return m.replace(/\S+@\S+\.\S+/g, '(gizli)').replace(/@[\p{L}\p{N}._]+/gu, '(gizli)').replace(/\+?\d[\d\s()-]{8,}\d/g, '(gizli)');
  }

  /* ---------- Motorla konuşma ---------- */
  async function istek(yontem, yol, govde) {
    if (window.ORNEK_ISTEK) return window.ORNEK_ISTEK(yontem, yol, govde);
    const c = await fetch(yol, {
      method: yontem, cache: 'no-store', signal: AbortSignal.timeout(30000),
      headers: govde ? { 'Content-Type': 'application/json' } : {},
      body: govde ? JSON.stringify(govde) : undefined,
    });
    const veri = await c.json().catch(() => ({}));
    if (!c.ok) {
      const e = new Error(veri.hata || 'Araç bu isteği yapamadı. Aracı kapatıp yeniden aç.');
      e.sunucu = true;
      throw e;
    }
    return veri;
  }
  const hataCumlesi = (e) => (e.sunucu ? temizle(e.message) : 'Araca ulaşılamadı. Aracın açık olduğuna bak.');

  let zamanlayici;
  async function yenile() {
    clearTimeout(zamanlayici);
    const nesil = ++D.nesil;
    try {
      const [durum, kisiler, ayar] = await Promise.all([
        istek('GET', '/api/durum'), istek('GET', '/api/kisiler'), D.ayar || istek('GET', '/api/ayarlar'),
      ]);
      if (nesil !== D.nesil) return; // Daha yeni bir istek yolda; eski cevap ekranı geri almasın.
      Object.assign(D, { durum, kisiler: kisiler.kisiler || [], ayar, kopuk: false });
      numaraVer(D.kisiler);
    } catch (e) {
      if (nesil !== D.nesil) return;
      D.kopuk = e.sunucu ? temizle(e.message) : true;
    }
    ciz();
    zamanlayici = setTimeout(yenile, YENILE_MS);
  }

  // Bir düğmenin işi: çift basmayı engeller, sonucu söyler, ekranı tazeler.
  async function yap(anahtar, yol, govde, basarili) {
    if (D.islemde.has(anahtar)) return false;
    D.islemde.add(anahtar);
    ciz();
    let oldu = false;
    try {
      await istek('POST', yol, govde);
      oldu = true;
      if (basarili) bildir(basarili);
    } catch (e) {
      bildir(hataCumlesi(e), true);
    }
    await yenile();
    D.islemde.delete(anahtar);
    ciz();
    return oldu;
  }

  let bildirimSuresi;
  function bildir(metin, kotu) {
    clearTimeout(bildirimSuresi);
    const b = $('bildirim');
    b.textContent = metin;
    b.classList.toggle('kotu', !!kotu);
    b.classList.add('acik');
    bildirimSuresi = setTimeout(bildirimiSil, kotu ? 9000 : 4500);
  }
  function bildirimiSil() { $('bildirim').classList.remove('acik'); $('bildirim').textContent = ''; }

  function sor(baslik, metin, evet) {
    const kutu = $('soru');
    $('soru-basligi').textContent = baslik;
    $('soru-metni').textContent = metin;
    $('soru-evet').textContent = evet;
    return new Promise((coz) => {
      let cevap = false;
      $('soru-evet').onclick = () => { cevap = true; kutu.close(); };
      $('soru-hayir').onclick = () => kutu.close();
      kutu.onclose = () => coz(cevap);
      kutu.showModal();
      $('soru-hayir').focus();
    });
  }

  /* ---------- Eylemler ---------- */
  const YER_TUTUCU = 'Buraya kendi bağlantını yaz'; // motor/ayarlar.py ile aynı
  const yerTutucuVar = (metin) => sade(metin).includes(sade(YER_TUTUCU));

  const enCok = (a) => Math.min(Math.floor(3600 / a.aralik_sn), a.saatlik_sinir);

  async function kipSec(kip) {
    if (!D.durum || D.durum.kip === kip) return;
    if (kip === 'otomatik') {
      const tamam = await sor('Otomatiğe geçilsin mi?',
        `${D.ayar.kelime} yazanlara sana sorulmadan mesaj gider, saatte en çok ${enCok(D.ayar)} kişiye. ` +
        (D.durum.deneme ? 'Deneme açık olduğu için şimdilik gerçek mesaj gitmez.' : 'Deneme kapalı: mesajlar gerçek.'),
        'Otomatiğe geç');
      if (!tamam) return;
    }
    yap('kip', '/api/kip', { kip }, {
      onay: 'Mesajlar artık senin onayınla gidecek.', otomatik: 'Otomatiğe geçildi.', durduruldu: 'Gönderim durdu.',
    }[kip]);
  }

  async function denemeDegistir() {
    const acik = !D.durum.deneme;
    if (!acik) {
      if (D.islemde.has('deneme')) return; // çift basınca iki soru açılmasın
      D.islemde.add('deneme');
      try {
        D.ayar = await istek('GET', '/api/ayarlar'); // başka sekmede değişmiş olabilir
      } catch (e) { return bildir(hataCumlesi(e), true); } finally { D.islemde.delete('deneme'); }
      if (yerTutucuVar(D.ayar.ikinci_mesaj)) {
        const ac = await sor('Önce kendi bağlantını yaz',
          `Deneme kapatılmadı, çünkü ikinci mesajda "${YER_TUTUCU}" yazısı duruyor ve kişilere böyle giderdi. ` +
          'Ayarlar\'daki İkinci mesaj kutusunda o yazının yerine kendi bağlantını koyup kaydet, sonra denemeyi kapat.',
          'Ayarları aç');
        if (ac) ayarlariAc('a-ikinci');
        return;
      }
      const kip = D.durum.kip;
      const tamam = await sor('Gerçek mesajlar gitsin mi?',
        'Deneme kapanınca mesajlar gerçek kişilere ulaşır ve geri alınamaz. ' +
        (kip === 'otomatik' ? 'Otomatik seçili: mesajlar sana sorulmadan gider.' :
          kip === 'onay' ? 'Yalnız onayladığın kişilere gider; denediğin kişiler de yeniden onayını bekler.' : 'Gönderim şu an durmuş durumda.'),
        'Denemeyi kapat');
      if (!tamam) return;
    }
    yap('deneme', '/api/deneme', { acik }, acik ? 'Deneme açıldı. Gerçek mesaj gitmez.' : 'Deneme kapandı. Mesajlar artık gerçek.');
  }

  const siraCumlesi = () => (D.durum.kip === 'durduruldu' ? 'Sıraya alındı. Gönderim durmuş, sen başlatınca işlenecek.' :
    D.durum.deneme ? 'Deneme açık: sıraya alındı, gerçek mesaj gitmeyecek.' : 'Sıraya alındı, sırası gelince mesaj gidecek.');
  const gonder = (k) => yap(k.id, '/api/onayla', { idler: [k.id] }, siraCumlesi());
  const atla = (k) => yap(k.id, '/api/atla', { id: k.id }, 'Atlandı, bu kişiye mesaj gitmeyecek.');

  async function hepsiniGonder() {
    // "tumu" yerine ekrandaki kişiler gider; soru açıkken gelen yeni yorum onaylanmış sayılmasın.
    const idler = D.kisiler.filter(topluGider).map((k) => k.id);
    const kalan = D.kisiler.filter((k) => k.durum === 'bekliyor').length - idler.length;
    const tamam = await sor(`${idler.length} kişiye mesaj gitsin mi?`,
      (D.durum.deneme ? 'Deneme açık olduğu için gerçek mesaj gitmez.' : `Mesajlar tek tek gider, saatte en çok ${enCok(D.ayar)} kişiye.`) +
      (kalan ? ` Adı gelmeyen ${kalan} kişi buna dahil değil, onları tek tek onayla.` : ''),
      `${idler.length} kişiye gönder`);
    if (tamam) yap('tumu', '/api/onayla', { idler }, siraCumlesi());
  }

  function maskeDegistir(acik) {
    D.maske = acik;
    bildirimiSil();
    ciz();
  }

  /* ---------- Çizim ---------- */
  function ciz() {
    const d = D.durum;
    const hazir = !!(d && D.kisiler);
    $('ornek-rozeti').hidden = !window.ORNEK_ISTEK;
    $('hesap').textContent = !d ? '' : !d.bagli ? 'Hesap bağlı değil' : D.maske ? 'Hesap bağlı' : '@' + d.hesap;
    $('maske-hali').textContent = D.maske ? 'Yayın maskesi açık' : 'Adlar ekranda görünüyor';
    $('maske-hali').classList.toggle('dikkat', !D.maske);
    $('maske-dugmesi').textContent = D.maske ? 'Adları göster' : 'Adları gizle';
    $('ayar-dugmesi').disabled = !hazir || !!D.kopuk;

    cizUyarilar(d);
    $('kumanda').hidden = !hazir || !d.bagli;
    cizBaglan(hazir && !d.bagli);
    $('kisiler').hidden = hazir && !d.bagli && !D.kisiler.length;
    if (hazir && d.bagli) cizKumanda(d);
    cizSayilar(d);
    cizListe(hazir);
    const bekleyen = (D.kisiler || []).filter((k) => k.durum === 'bekliyor').length;
    document.title = (bekleyen ? `(${bekleyen}) ` : '') + 'Instagram cevap otomasyonu';
  }

  // Aynı içeriği yeniden kurmaz: odak kaybolmaz, ekran okuyucu tekrar etmez.
  function degistiyse(el, imza, kur) {
    if (el.imza === imza) return;
    el.imza = imza;
    el.replaceChildren(...[kur()].flat().filter(Boolean));
  }

  function cizUyarilar(d) {
    const kopuk = $('kopuk');
    kopuk.hidden = !(D.kopuk && d);
    degistiyse(kopuk, String(D.kopuk), () => h('p', {}, h('strong', {}, 'Araca ulaşılamıyor. '),
      typeof D.kopuk === 'string' ? D.kopuk : 'Aşağıdaki bilgiler eski olabilir. Aracı yeniden açınca ekran kendiliğinden düzelir.'));

    const e = d && d.son_hata;
    const kutu = $('son-hata');
    kutu.hidden = !e || D.kapatilanHata === e.zaman;
    degistiyse(kutu, e ? [e.zaman, e.mesaj, D.maske, D.kisiler.length].join('|') : '', () => e && [
      h('p', {}, h('strong', {}, saat(e.zaman) + ' '), temizle(e.mesaj)),
      h('button', { type: 'button', sinif: 'dugme', onclick: () => { D.kapatilanHata = e.zaman; ciz(); } }, 'Tamam, gördüm'),
    ]);
  }

  function cizKumanda(d) {
    const kelime = D.ayar.kelime;
    degistiyse($('cumle'), d.kip + kelime, () => {
      const balon = h('span', { sinif: 'balon' }, kelime);
      if (d.kip === 'durduruldu') return [balon, ' yazanlara şu an mesaj gitmiyor.'];
      if (d.kip === 'otomatik') return [balon, ' yazanlara mesaj kendiliğinden gider.'];
      return [balon, ' yazanlara mesaj, sen onaylayınca gider.'];
    });
    $('kumanda').dataset.kip = d.kip;
    $('tarama').textContent = !d.son_tarama ? 'Yorumlara henüz bakılmadı.' :
      `Yorumlara son bakış ${saat(d.son_tarama)}` + (d.sonraki_tarama ? `, sıradaki ${saat(d.sonraki_tarama)}.` : '.');
    $('tara-dugmesi').disabled = !!D.kopuk || D.islemde.has('tara');
    document.querySelectorAll('#kip button').forEach((b) => {
      b.setAttribute('aria-pressed', String(b.dataset.kip === d.kip));
      b.disabled = !!D.kopuk || D.islemde.has('kip');
    });
    $('deneme').setAttribute('aria-checked', String(!!d.deneme));
    $('deneme').disabled = !!D.kopuk || D.islemde.has('deneme');
    $('deneme-aciklama').textContent = d.deneme ? 'açık: gerçek mesaj gitmez' : 'kapalı: mesajlar gerçek';
  }

  function cizSayilar(d) {
    // Sayılar listeden çıkar: motorun sayacı denemede işlenenleri de "giden" sayar.
    const sayac = Object.fromEntries(SUZGECLER.map((s) => [s.ad, (D.kisiler || []).filter(s.tut).length]));
    const gorunen = SUZGECLER.filter((s) => s.ad !== 'hata' || sayac.hata > 0);
    if (!gorunen.some((s) => s.ad === D.suzgec)) D.suzgec = 'yazan';
    const alan = $('sayilar');
    if (alan.children.length !== gorunen.length) {
      alan.replaceChildren(...gorunen.map((s) => h('button', {
        type: 'button', 'data-suzgec': s.ad,
        onclick: () => { D.suzgec = s.ad; D.gosterilen = SAYFA; ciz(); },
      }, h('span', { sinif: 'sayi' }), h('span', {}, s.yazi))));
    }
    [...alan.children].forEach((b) => {
      b.disabled = !d;
      b.setAttribute('aria-pressed', String(b.dataset.suzgec === D.suzgec));
      b.firstChild.textContent = d ? String(sayac[b.dataset.suzgec]) : '–';
    });
  }

  function cizListe(hazir) {
    const alan = $('liste');
    alan.setAttribute('aria-busy', String(!hazir && !D.kopuk));
    if (!hazir) {
      return degistiyse(alan, 'yok' + D.kopuk, () => (D.kopuk ? bosKutu('Araca ulaşılamadı',
        typeof D.kopuk === 'string' ? D.kopuk : 'Araç kapalı görünüyor. Mac\'te BASLA.command, Windows\'ta BASLA.bat dosyasını aç.',
        h('button', { type: 'button', sinif: 'dugme ana', onclick: yenile }, 'Yeniden dene')) : [
        h('p', { sinif: 'gizli-yazi', role: 'status' }, 'Kişiler yükleniyor'),
        ...Array.from({ length: 4 }, () => h('div', { sinif: 'iskelet', 'aria-hidden': 'true' })),
      ]));
    }

    const suzgec = SUZGECLER.find((s) => s.ad === D.suzgec);
    const uyan = D.kisiler.filter(suzgec.tut).sort((a, b) => String(b.yorum_zamani).localeCompare(String(a.yorum_zamani)));
    if (!uyan.length) {
      return degistiyse(alan, 'bos' + D.suzgec + D.ayar.kelime, () => bosKutu(suzgec.bos, D.suzgec === 'yazan'
        ? `Gönderilerinden birine ${D.ayar.kelime} yazılınca kişi burada görünür. Aracın ilk açılışından önceki yorumlar gelmez.` : ''));
    }

    const bekleyen = uyan.filter((k) => k.durum === 'bekliyor');
    const toplu = bekleyen.filter(topluGider).length;
    const sirali = [...bekleyen, ...uyan.filter((k) => k.durum !== 'bekliyor')];
    const parca = sirali.slice(0, D.gosterilen);
    const kilit = !!D.kopuk || D.islemde.has('tumu');
    const imza = JSON.stringify([D.suzgec, D.maske, kilit, D.ayar.kelime, uyan.length, parca, parca.map((k) => [numaralar.get(k.id), D.islemde.has(k.id)])]);
    degistiyse(alan, imza, () => {
      const odak = alan.contains(document.activeElement) && document.activeElement.dataset.sira;
      const ul = (kisiler) => h('ul', { sinif: 'kisi-listesi' }, kisiler.map((k) => satir(k, kilit)));
      const ust = parca.filter((k) => k.durum === 'bekliyor');
      const alt = parca.filter((k) => k.durum !== 'bekliyor');
      const sonuc = [];
      if (ust.length) {
        sonuc.push(h('div', { sinif: 'grup-basi' }, h('h3', {}, 'Onayını bekleyenler'),
          toplu > 1 && h('button', { type: 'button', sinif: 'dugme', 'data-sira': 'tumu', disabled: kilit, onclick: hepsiniGonder }, toplu < bekleyen.length ? `Adı gelen ${toplu} kişiye gönder` : `${toplu} kişinin hepsine gönder`)), ul(ust));
      }
      if (alt.length) sonuc.push(ust.length ? h('div', { sinif: 'grup-basi' }, h('h3', {}, 'Diğerleri')) : null, ul(alt));
      if (uyan.length > parca.length) {
        sonuc.push(h('button', { type: 'button', sinif: 'dugme daha', 'data-sira': 'daha', onclick: () => { D.gosterilen += SAYFA; ciz(); } }, `${uyan.length - parca.length} kişi daha var, göster`));
      }
      if (odak) queueMicrotask(() => (alan.querySelector(`[data-sira="${odak}"]:not(:disabled)`) || $('liste-basligi')).focus({ preventScroll: true }));
      return sonuc;
    });
  }

  function satir(k, kilit) {
    const mesgul = kilit || D.islemde.has(k.id);
    const no = numaralar.get(k.id);
    const ad = gorunenAd(k);
    const link = !D.maske && /^https:\/\/(www\.)?instagram\.com\//.test(k.gonderi_link || '') ? k.gonderi_link : null;
    const zamanlar = [
      k.ilk_mesaj_zamani && (k.durum === 'gonderildi' ? '' : 'İlk mesaj ') + saat(k.ilk_mesaj_zamani),
      k.ikinci_mesaj_zamani && `ikinci ${saat(k.ikinci_mesaj_zamani)}`,
    ].filter(Boolean).join(', ');
    // Denemede işlenen kişiye mesaj gitmedi; ekran gitmiş gibi göstermez.
    const denendi = k.deneme && ['gonderildi', 'cevap_yazdi', 'link_gitti'].includes(k.durum);
    return h('li', { sinif: 'kisi', 'data-durum': denendi ? 'denendi' : k.durum },
      h('div', { sinif: 'kim' }, h('strong', {}, ad), h('time', { datetime: k.yorum_zamani }, saat(k.yorum_zamani))),
      h('div', { sinif: 'yorum' }, h('p', { sinif: D.maske ? 'maskeli' : null }, gorunenYorum(k)),
        k.durum === 'bekliyor' && adsiz(k) && h('p', { sinif: 'neden' }, 'Adı gelmedi, tek tek onayla'),
        link && h('a', { href: link, target: '_blank', rel: 'noopener noreferrer' }, k.gonderi || 'Gönderiyi aç')),
      h('div', { sinif: 'hal' }, h('span', { sinif: 'rozet' }, denendi ? 'Denendi, mesaj gitmedi' : DURUMLAR[k.durum] || 'Durumu bilinmiyor'),
        zamanlar && !denendi && h('span', { sinif: 'zamanlar' }, zamanlar),
        k.hata && h('span', { sinif: 'neden' }, temizle(k.hata)),
        // Sonucu belirsiz istek yeniden gönderilmez; kişiye iki mesaj gitmesin.
        k.durum === 'hata' && !/belirsiz/i.test(k.hata || '') && h('button', {
          type: 'button', sinif: 'dugme', 'data-sira': 'y' + no, disabled: mesgul, 'aria-label': `Yeniden gönder: ${ad}`, onclick: () => gonder(k),
        }, 'Yeniden gönder')),
      k.durum === 'bekliyor' && h('div', { sinif: 'eylem' },
        h('button', { type: 'button', sinif: 'dugme', 'data-sira': 'a' + no, disabled: mesgul, 'aria-label': `Atla: ${ad}`, onclick: () => atla(k) }, 'Atla'),
        h('button', { type: 'button', sinif: 'dugme ana', 'data-sira': 'g' + no, disabled: mesgul, 'aria-label': `Mesaj gönder: ${ad}`, onclick: () => gonder(k) }, 'Mesaj gönder')));
  }

  const bosKutu = (baslik, metin, dugme) => h('div', { sinif: 'bos' }, h('p', { sinif: 'bos-baslik' }, baslik), metin && h('p', {}, metin), dugme);

  /* ---------- Hesap bağlama ---------- */
  function anahtarAlani(kimlik, dugmeYazisi, bitince) {
    const hata = h('p', { sinif: 'alan-hatasi', id: kimlik + '-hata', role: 'alert' });
    const kutu = h('input', {
      type: 'password', id: kimlik, autocomplete: 'off', spellcheck: 'false', autocapitalize: 'off',
      'data-1p-ignore': true, 'data-lpignore': 'true', 'aria-describedby': kimlik + '-hata ' + kimlik + '-not',
    });
    const dugme = h('button', { type: 'button', sinif: 'dugme ana' }, dugmeYazisi);
    async function kaydet() {
      if (dugme.disabled) return;
      let anahtar = kutu.value.trim();
      kutu.value = ''; // Sonuç ne olursa olsun anahtar ekranda kalmaz.
      hata.textContent = '';
      if (!anahtar) { hata.textContent = 'Önce anahtarı yapıştır.'; kutu.focus(); return; }
      dugme.disabled = true;
      dugme.textContent = 'Instagram\'a soruluyor…';
      try {
        const sozu = istek('POST', '/api/baglan', { anahtar });
        anahtar = null;
        await sozu;
        bildir('Hesap bağlandı.');
        await yenile();
        if (bitince) bitince();
      } catch (e) {
        hata.textContent = hataCumlesi(e);
        kutu.focus();
      }
      dugme.disabled = false;
      dugme.textContent = dugmeYazisi;
    }
    dugme.addEventListener('click', kaydet);
    kutu.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); kaydet(); } });
    return h('div', { sinif: 'alan' }, h('label', { for: kimlik }, 'Instagram anahtarı'),
      h('div', { sinif: 'yan-yana' }, kutu, dugme), hata,
      h('p', { sinif: 'not', id: kimlik + '-not' }, 'Anahtar yalnız bu bilgisayarda saklanır ve bir daha gösterilmez.'));
  }

  function cizBaglan(acik) {
    const alan = $('baglan');
    alan.hidden = !acik;
    degistiyse(alan, String(acik), () => acik && [
      h('h2', { id: 'baglan-basligi' }, 'Instagram hesabını bağla'),
      h('p', {}, 'Meta panelinde ürettiğin anahtarı buraya yapıştır. Nasıl alınacağı KURULUM.md dosyasında adım adım yazıyor.'),
      anahtarAlani('anahtar', 'Hesabı bağla', () => $('liste-basligi').focus()),
    ]);
  }

  /* ---------- Ayarlar ---------- */
  const bayt = (m) => new TextEncoder().encode(m).length;
  const LINK = /https?:\/\/|www\.|\b[\w-]+\.(com|net|org|io|co|me|tr|link|app|ly|gg|ai|dev|shop|store|site|xyz|be|page)\b/i;

  async function ayarlariAc(odak) {
    try {
      D.ayar = await istek('GET', '/api/ayarlar');
    } catch (e) { return bildir(hataCumlesi(e), true); }
    const a = D.ayar;
    const kutu = $('ayarlar');

    const alan = (kimlik, etiket, girdi, not) => {
      girdi.id = kimlik;
      girdi.setAttribute('aria-describedby', `${kimlik}-hata${not ? ` ${kimlik}-not` : ''}`);
      return h('div', { sinif: 'alan' }, h('label', { for: kimlik }, etiket), girdi,
        not && h('p', { sinif: 'not', id: kimlik + '-not' }, not),
        h('p', { sinif: 'alan-hatasi', id: kimlik + '-hata' }));
    };
    const kelime = h('input', { type: 'text', deger: a.kelime, maxlength: 40, autocomplete: 'off' });
    const cevaplar = h('textarea', { rows: 4, deger: a.yorum_cevaplari.join('\n') });
    const ilk = h('textarea', { rows: 4, deger: a.ilk_mesaj });
    const ikinci = h('textarea', { rows: 4, deger: a.ikinci_mesaj });
    const araliklar = [...new Set([120, 180, 300, 600, 900, a.aralik_sn])].sort((x, y) => x - y);
    const aralik = h('select', {}, araliklar.map((s) => h('option', { value: s, selected: s === a.aralik_sn },
      s % 60 ? `${s} saniye` : `${s / 60} dakika`)));
    const sinir = h('input', { type: 'number', min: 1, max: 750, step: 1, inputmode: 'numeric', deger: a.saatlik_sinir });
    const hiz = h('p', { sinif: 'hiz', 'aria-live': 'polite' });
    const hizYaz = () => {
      const n = enCok({ aralik_sn: +aralik.value, saatlik_sinir: +sinir.value });
      hiz.textContent = n > 0 ? `Bu ayarla saatte en çok ${n} kişiye mesaj gider.` : '';
    };
    const durumYazisi = h('p', { sinif: 'alt-yazi', role: 'status' });
    const kaydetDugmesi = h('button', { type: 'submit', sinif: 'dugme ana' }, 'Ayarları kaydet');
    const birak = h('button', { type: 'button', sinif: 'dugme', hidden: true, onclick: () => kutu.close() }, 'Kaydetmeden kapat');

    const oku = () => ({
      kelime: kelime.value.trim(),
      yorum_cevaplari: cevaplar.value.split('\n').map((s) => s.trim()).filter(Boolean),
      ilk_mesaj: ilk.value.trim(), ikinci_mesaj: ikinci.value.trim(),
      aralik_sn: +aralik.value, saatlik_sinir: +sinir.value,
    });
    const kayitli = JSON.stringify(oku());
    const kirli = () => JSON.stringify(oku()) !== kayitli;
    const kapatmayiDene = () => {
      if (!kirli()) return kutu.close();
      durumYazisi.textContent = 'Kaydetmediğin değişiklik var.';
      birak.hidden = false;
      kaydetDugmesi.focus();
    };

    function denetle(y) {
      const h1 = {};
      if (sade(y.kelime).length < 2) h1['a-kelime'] = 'En az iki harfli bir kelime yaz.';
      if (!y.yorum_cevaplari.length) h1['a-cevaplar'] = 'En az bir yorum cevabı yaz.';
      if (!y.ilk_mesaj) h1['a-ilk'] = 'İlk mesaj boş olamaz.';
      else if (LINK.test(y.ilk_mesaj)) h1['a-ilk'] = 'İlk mesajda bağlantı olamaz. Bağlantıyı ikinci mesaja taşı.';
      else if (bayt(y.ilk_mesaj) > 1000) h1['a-ilk'] = 'Mesaj Instagram sınırını aşıyor, biraz kısalt.';
      if (!y.ikinci_mesaj) h1['a-ikinci'] = 'İkinci mesaj boş olamaz.';
      else if (bayt(y.ikinci_mesaj) > 1000) h1['a-ikinci'] = 'Mesaj Instagram sınırını aşıyor, biraz kısalt.';
      else if (!D.durum.deneme && yerTutucuVar(y.ikinci_mesaj)) h1['a-ikinci'] = `Deneme kapalı. "${YER_TUTUCU}" yazısının yerine kendi bağlantını koy.`;
      if (!Number.isInteger(y.saatlik_sinir) || y.saatlik_sinir < 1 || y.saatlik_sinir > 750) h1['a-sinir'] = '1 ile 750 arasında bir sayı yaz.';
      return h1;
    }
    function hatalariYaz(hatalar) {
      ['a-kelime', 'a-cevaplar', 'a-ilk', 'a-ikinci', 'a-sinir'].forEach((k) => {
        $(k + '-hata').textContent = hatalar[k] || '';
        $(k).setAttribute('aria-invalid', String(!!hatalar[k]));
      });
      const ilkHata = Object.keys(hatalar)[0];
      if (ilkHata) $(ilkHata).focus();
      return !ilkHata;
    }

    const form = h('form', { novalidate: true, onsubmit: async (e) => {
      e.preventDefault();
      const y = oku();
      durumYazisi.textContent = '';
      if (!hatalariYaz(denetle(y))) return;
      kaydetDugmesi.disabled = true;
      try {
        await istek('POST', '/api/ayarlar', y);
        D.ayar = { ...a, ...y };
        kutu.close();
        bildir('Ayarlar kaydedildi.');
        yenile();
      } catch (hata) { durumYazisi.textContent = hataCumlesi(hata); }
      kaydetDugmesi.disabled = false;
    }, oninput: hizYaz },
      h('div', { sinif: 'ayar-basi' }, h('h2', { id: 'ayar-basligi' }, 'Ayarlar'),
        h('button', { type: 'button', sinif: 'dugme', onclick: kapatmayiDene }, 'Kapat')),
      h('div', { sinif: 'ayar-govde' },
        alan('a-kelime', 'Yoruma yazılacak kelime', kelime, 'Büyük ya da küçük harf fark etmez.'),
        alan('a-cevaplar', 'Yorumun altına yazılacak cevaplar', cevaplar, 'Her satır ayrı bir cevap. Araç her kişide birini kullanır.'),
        alan('a-ilk', 'İlk mesaj', ilk, 'Yorum yazana gider. İçinde bağlantı olamaz.'),
        alan('a-ikinci', 'İkinci mesaj', ikinci, 'Kişi ilk mesaja cevap yazınca bir kez gider. Bağlantıyı buraya koy.'),
        h('div', { sinif: 'iki-alan' },
          alan('a-aralik', 'İki kişi arasında bekle', aralik),
          alan('a-sinir', 'Saatte en çok kişi', sinir)),
        hiz,
        h('details', {}, h('summary', {}, 'Instagram anahtarını değiştir'), anahtarAlani('yeni-anahtar', 'Anahtarı değiştir'))),
      h('div', { sinif: 'ayar-alti' }, durumYazisi, birak, kaydetDugmesi));

    kutu.oncancel = (e) => { e.preventDefault(); kapatmayiDene(); };
    kutu.onclose = () => kutu.replaceChildren();
    kutu.replaceChildren(form);
    hizYaz();
    kutu.showModal();
    (odak ? $(odak) : kelime).focus();
  }

  /* ---------- Başlat ---------- */
  $('maske-dugmesi').addEventListener('click', () => maskeDegistir(!D.maske));
  $('ayar-dugmesi').addEventListener('click', () => ayarlariAc());
  $('deneme').addEventListener('click', denemeDegistir);
  $('tara-dugmesi').addEventListener('click', () => yap('tara', '/api/tara', {}, 'Yorumlara bakıldı.'));
  $('kip').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) kipSec(b.dataset.kip); });
  // Tarayıcının "geri" önbelleğinden dönen sayfa da maskeli açılır.
  addEventListener('pageshow', (e) => { if (e.persisted) maskeDegistir(true); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) yenile(); });

  ciz();
  yenile();
})();
