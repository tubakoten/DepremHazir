// Hazır sorular ve "uygulamada aç" düğmesi. Yalnız saf TypeScript modülü yüklenir.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const ts = require('typescript');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function yukle() {
  const file = path.resolve(__dirname, '../src/data/asistanOneriler.ts');
  const code = ts.transpileModule(fs.readFileSync(file, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const exports = {};
  vm.runInNewContext(code, { exports, require: () => ({}) });
  return exports;
}

const { onerilenSorular, asistanEylemi, GENEL_SORULAR } = yukle();
const bos = { has_infant: null, has_child: null, pets: null };

test('profil yoksa genel sorular', () => {
  assert.deepEqual(onerilenSorular(null), GENEL_SORULAR);
});

test('hane profiline göre kişisel sorular başa gelir', () => {
  const s = onerilenSorular({ ...bos, has_infant: true, pets: ['cat'] });
  assert.equal(s[0], 'Bebeğim var, çantaya ne eklemeliyim?');
  assert.equal(s[1], 'Evcil hayvanım için çantaya ne koymalıyım?');
  assert.equal(s.length, GENEL_SORULAR.length + 2);
});

test('sorulan soru listeden çıkar (büyük/küçük harf fark etmez)', () => {
  const s = onerilenSorular(null, ['  deprem anında ne yapmalıyım? ']);
  assert.ok(!s.includes('Deprem anında ne yapmalıyım?'));
  assert.equal(s.length, GENEL_SORULAR.length - 1);
});

test('toplanma ve buluşma soruları haritaya yönlendirir', () => {
  assert.equal(asistanEylemi('Buluşma noktasını nasıl seçerim?').hedef, '/harita');
  assert.equal(asistanEylemi('TOPLANMA alanımı nereden öğrenirim?').hedef, '/harita');
});

test('çanta ve sabitleme soruları hazırlık sekmesine', () => {
  assert.equal(asistanEylemi('Deprem çantasına ne koymalıyım?').hedef, '/hazirlik');
  assert.equal(asistanEylemi('Evde neleri sabitlemeliyim?').hedef, '/hazirlik');
});

test('ilgisiz soruda düğme yok', () => {
  assert.equal(asistanEylemi('Deprem anında ne yapmalıyım?'), null);
});
