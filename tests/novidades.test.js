const test = require('node:test');
const assert = require('node:assert');
const { novidadesResumo, novidadesGrupos, novidadesDetalhe, novidadesNaoVistas } = require('../web/telas/novidades.js');

const n = (tipo, resto = {}) => ({ tipo, titulo: 'T', curso: null, detalhe: '', mudou: false, antes: null, quando: '2026-12-22T10:00:00', ...resto });

test('resumo conta por tipo, no singular e no plural', () => {
  assert.equal(novidadesResumo([n('aviso'), n('nota'), n('aviso'), n('aviso')]), '3 avisos novos e 1 nota nova');
  assert.equal(novidadesResumo([n('tarefa', { mudou: true })]), '1 prazo mudado');
  assert.equal(novidadesResumo([n('arquivo'), n('pagina'), n('link')]), '3 materiais novos', 'arquivo, página e link são materiais');
  assert.equal(novidadesResumo([n('aviso'), n('mensagem'), n('nota'), n('tarefa'), n('falta')]), '1 aviso novo, 1 conversa com mensagem nova, 1 nota nova e mais 2 novidades');
  assert.equal(novidadesResumo([n('aviso'), n('mensagem'), n('nota'), n('tarefa')]), '1 aviso novo, 1 conversa com mensagem nova, 1 nota nova e 1 tarefa nova', 'um tipo só não vira "mais 1"');
});

test('resumo não leva título, curso nem nota', () => {
  assert.equal(novidadesResumo([n('nota', { titulo: 'Segredo', curso: 'Curso', detalhe: '97.5' })]), '1 nota nova');
});

test('agrupa por atualização, na ordem em que vieram', () => {
  const itens = [n('aviso', { titulo: 'a' }), n('nota', { titulo: 'b' }), n('aviso', { titulo: 'c', quando: '2026-12-20T09:00:00' })];
  assert.deepEqual(novidadesGrupos(itens).map(([q, l]) => [q, l.map(i => i.titulo)]), [['2026-12-22T10:00:00', ['a', 'b']], ['2026-12-20T09:00:00', ['c']]]);
});

test('não vistas são as de depois da última vista', () => {
  const itens = [n('aviso'), n('aviso', { quando: '2026-12-20T09:00:00' })];
  assert.deepEqual([novidadesNaoVistas(itens, undefined), novidadesNaoVistas(itens, '2026-12-20T09:00:00'), novidadesNaoVistas(itens, '2026-12-22T10:00:00')], [2, 1, 0]);
});

test('detalhe diz o que é e o que era', () => {
  const d = (tipo, detalhe, antes) => novidadesDetalhe(n(tipo, { detalhe, antes: antes ?? null, mudou: antes !== undefined }));
  assert.equal(d('nota', '8.5'), 'nota 8,5');
  assert.equal(d('nota', '8.5', '7'), 'nota de 7 para 8,5');
  assert.equal(d('nota', 'complete'), 'nota Cumprida');
  assert.equal(d('tarefa', ''), 'sem prazo');
  assert.equal(d('tarefa', '2026-12-24T23:59', ''), 'prazo marcado para 24/12/2026 23:59');
  assert.equal(d('tarefa', '', '2026-12-24T23:59'), 'agora sem prazo, antes era 24/12/2026 23:59');
  assert.equal(d('prova', '2026-12-24T19:00', '2026-12-20'), 'data mudou de 20/12/2026 para 24/12/2026 19:00');
  assert.equal(d('falta', '1'), '1 falta no total');
  assert.equal(d('falta', '4', '2'), 'de 2 para 4 faltas');
  assert.equal(d('mensagem', '2026-12-20T22:10'), 'em 20/12/2026 22:10');
  assert.equal(d('aviso', ''), '');
});
