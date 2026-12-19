/* global __dirname */
const { test } = require('node:test');
const assert = require('node:assert/strict');
const ts = require('typescript');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function istemci(post) {
  const source = fs.readFileSync(path.join(__dirname, '../src/data/kisiselPlan.ts'), 'utf8');
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  });
  const exports = {};
  vm.runInNewContext(outputText, { exports, require: () => ({ http: { post } }) });
  return exports.planGetir;
}

const madde = { metin: 'Örnek', belge: 'Belge', sayfa: 1, kaynakId: 'k' };
const yanit = m => ({ bolumler: Array.from({ length: 4 }, (_, i) => ({
  baslik: 'Başlık ' + i, maddeler: [m],
})) });

test('profil onayı ve mahalle kodu istek gövdesindedir', async () => {
  const getir = istemci(async (yol, istek) => {
    assert.equal(yol, '/plan');
    assert.equal(istek.onaylandi, true);
    assert.equal(istek.profil.has_infant, true);
    assert.equal(istek.uavtKodu, '40509');
    return yanit(madde);
  });
  assert.equal((await getir({ has_infant: true }, '40509')).bolumler.length, 4);
});

test('eksik bölüm, sayfa veya kaynak reddedilir', async () => {
  for (const veri of [{ bolumler: [] }, yanit({ ...madde, kaynakId: '' }), yanit({ ...madde, sayfa: 0 })]) {
    await assert.rejects(istemci(async () => veri)({}, '40509'), /Kaynaklı plan/);
  }
});

test('bağlantı döndüğünde tekrar istek yapılabilir', async () => {
  let bagli = false;
  const getir = istemci(async () => {
    if (!bagli) throw new Error('çevrimdışı');
    return yanit(madde);
  });
  await assert.rejects(getir({}, '40509'), /çevrimdışı/);
  bagli = true;
  assert.equal((await getir({}, '40509')).bolumler.length, 4);
});
