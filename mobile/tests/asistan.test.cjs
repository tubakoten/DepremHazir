// Node test ortamında yalnız yerel TypeScript modüllerini yükle. Cihaz depolaması kullanılmaz.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const ts = require('typescript');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function asistan(fetch, kaynakTesti = false) {
  const root = path.resolve(__dirname, '../src');
  function load(file) {
    const exports = {};
    const code = ts.transpileModule(fs.readFileSync(file + '.ts', 'utf8'), {
      compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
    }).outputText;
    const requireLocal = (name) => {
      if (name.startsWith('./mock/') || name.startsWith('@react-native-')) return {};
      return load(path.resolve(path.dirname(file), name));
    };
    vm.runInNewContext(code, {
      require: requireLocal, exports, fetch, AbortController, setTimeout, clearTimeout,
      process: { env: { EXPO_PUBLIC_DATA_SOURCE: 'api' } },
    });
    return exports;
  }
  if (kaynakTesti) return load(path.join(root, 'data/asistanKaynaklari'));
  return load(path.join(root, 'data/repositories')).asistanRepo;
}

test('ağ kesilince anlaşılır uyarı', async () => {
  const repo = asistan(async () => { throw new TypeError('Network request failed'); });
  await assert.rejects(repo.sor('soru', null), /Asistan internet bağlantısı gerektirir/);
});

test('sunucu hatası bağlantı uyarısıyla karışmaz', async () => {
  const repo = asistan(async () => Response.json({ detail: 'Geçici hata' }, { status: 503 }));
  await assert.rejects(repo.sor('soru', null), /Geçici hata/);
});

test('gerçek API yolu ve gövdesi', async () => {
  let request;
  const repo = asistan(async (url, init) => {
    request = [url, init.method, JSON.parse(init.body)];
    return Response.json({ cevap: 'deneme', kaynaklar: [], demo: false });
  });
  assert.equal((await repo.sor('soru', null)).cevap, 'deneme');
  assert.deepEqual(request, ['http://localhost:8000/asistan/sor', 'POST', { soru: 'soru', profil: null }]);
});

test('eksik veya bozuk yanıtlar ekran oluşturulmadan reddedilir', async () => {
  const temel = { cevap: 'Örnek', kaynaklar: [], demo: false };
  const kaynak = { baslik: 'Belge', kurum: 'AFAD', sayfa: 1 };
  for (const yanit of [
    null, { ...temel, cevap: ' ' }, { ...temel, kaynaklar: [null] },
    { ...temel, kaynaklar: 'hata' }, { ...temel, kaynaktaVar: true },
    { ...temel, kaynaklar: [{ ...kaynak, baslik: {} }] },
    { ...temel, kaynaklar: [{ ...kaynak, sayfa: -1 }] },
    { ...temel, kaynaklar: [{ ...kaynak, url: {} }] },
  ]) {
    const repo = asistan(async () => Response.json(yanit));
    await assert.rejects(repo.sor('soru', null), /Geçersiz asistan yanıtı/);
  }
});

test('bağlantı geri geldiğinde aynı istemciyle kaynaklı yanıt alınır', async () => {
  let kesik = true;
  const kaynak = { id: 'k', baslik: 'Belge', kurum: 'AFAD', sayfa: 2, url: 'https://www.afad.gov.tr/' };
  const repo = asistan(async () => {
    if (kesik) throw new TypeError('Network request failed');
    return Response.json({ cevap: 'Örnek', kaynaklar: [kaynak], demo: false, kaynaktaVar: true });
  });
  await assert.rejects(repo.sor('soru', null), /Asistan internet bağlantısı gerektirir/);
  kesik = false;
  assert.deepEqual((await repo.sor('soru', null)).kaynaklar, [kaynak]);
});

test('aynı sayfadaki parçalar tek satır olur, diğer sayfalar ve asıl veriler korunur', () => {
  const { gorunenKaynaklar } = asistan(null, true);
  const ilk = { kurum: 'AFAD', baslik: 'Belge', sayfa: 18, id: 'a' };
  const liste = [ilk, { ...ilk, id: 'b' }, { ...ilk, id: 'c', sayfa: 19 }];
  assert.deepEqual(Array.from(gorunenKaynaklar(liste), k => k.id), ['a', 'c']);
  assert.equal(liste.length, 3);
});
