const test = require('node:test');
const assert = require('node:assert');
const { diasAte, emDias, dataBR } = require('../web/modulos.js');

test('dias contam pelo calendário, inclusive perto da meia-noite', () => {
  const tarde = new Date(2026, 11, 21, 23, 50);
  assert.deepEqual(['2026-12-21T08:00', '2026-12-22T00:10', '2027-01-05', '2026-12-20T23:59'].map(d => diasAte(d, tarde)), [0, 1, 15, -1]);
  assert.deepEqual([0, 1, -1, 5, -3].map(emDias), ['hoje', 'amanhã', 'ontem', 'em 5 dias', 'há 3 dias']);
  assert.deepEqual([dataBR('2026-12-21T23:59'), dataBR('2026-12-21'), dataBR(null)], ['21/12/2026 23:59', '21/12/2026', '']);
});

test('as telas convivem num script só, sem nomes repetidos', () => {
  const fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
  const web = path.join(__dirname, '..', 'web'), ler = f => fs.readFileSync(path.join(web, f), 'utf8');
  const telas = fs.readdirSync(path.join(web, 'telas')).filter(f => f.endsWith('.js')).sort().map(f => ler(`telas/${f}`));
  /* o navegador junta tudo no mesmo escopo: um const repetido derruba o app inteiro */
  new vm.Script([ler('regras.js'), ler('tabela.js'), ler('modulos.js'), ler('busca.js'), ...telas, ler('app.js')].join('\n'));
});

test('idade da cópia e troca de conta', () => {
  const m = require('../web/modulos.js');
  assert.equal(m.idadeEmDias('01/11/2026 08:00', new Date(2026, 11, 22, 1)), 51);
  assert.equal(m.idadeEmDias('', new Date()), null);
  m.registrarTela({ id: 'x', modulo: 'x', estado: { aberto: null, lista: [] } });
  const t = m.TELAS.find(t => t.id === 'x');
  Object.assign(t.estado, { aberto: 3, extra: 1 }); t.estado.lista.push(9); m.MODULOS.x = { dados: 1 };
  m.esquecerTelas();
  assert.deepEqual([t.estado, m.MODULOS], [{ aberto: null, lista: [] }, {}]);
});
