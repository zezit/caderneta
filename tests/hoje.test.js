const test = require('node:test');
const assert = require('node:assert');
const { hojeClassificar, hojeResumo, hojeLinha } = require('../web/telas/hoje.js');

Object.assign(globalThis, {esc: String, linkFora: (u, t) => t});        /* peças de app.js que a linha usa */
const agora = new Date(2026, 11, 22, 10, 0);
const item = (id, quando, extra = {}) => ({id, quando, tipo: 'tarefa', situacao: 'pendente', exige: true, fecha: null, entregue_em: null, ...extra});
const grupos = (itens, quando = agora) => Object.fromEntries(Object.entries(hojeClassificar(itens, quando)).filter(([, v]) => v.length).map(([k, v]) => [k, v.map(i => i.id)]));

test('separa pelos dias que faltam', () => {
  assert.deepEqual(grupos([item('a', '2026-12-22T23:59'), item('b', '2026-12-23T00:10'), item('c', '2026-12-29T23:59'), item('d', '2026-12-30T00:00')]),
    {hoje: ['a'], semana: ['b', 'c'], depois: ['d']});
});

test('atrasada só depois do minuto do prazo', () => {
  const i = [item('a', '2026-12-22T10:00')];
  assert.deepEqual(grupos(i), {hoje: ['a']});
  assert.deepEqual(grupos(i, new Date(2026, 11, 22, 10, 1)), {atrasadas: ['a']});
});

test('mais de 60 dias é antiga, e a mais recente vem primeiro', () => {
  assert.deepEqual(grupos([item('velha', '2025-11-10T23:59'), item('d61', '2026-10-22T23:59'), item('d60', '2026-10-23T23:59'), item('nova', '2026-12-10T23:59')]),
    {atrasadas: ['nova', 'd60'], antigas: ['d61', 'velha']});
});

test('sem entrega exigida nunca fica atrasada', () => {
  assert.deepEqual(grupos([item('papel', '2026-12-10T10:00', {situacao: 'sem_entrega', exige: false}), item('talvez', '2026-12-11T10:00', {exige: null}),
    item('cedo', '2026-12-22T08:00', {situacao: 'sem_entrega', exige: false})]), {hoje: ['cedo'], passaram: ['talvez', 'papel']});
});

test('entregue sai dos prazos, mesmo com data à frente', () => {
  assert.deepEqual(grupos([item('a', '2026-12-10T10:00', {situacao: 'corrigida'}), item('b', '2026-12-28T10:00', {situacao: 'entregue'}),
    item('c', null, {situacao: 'entregue', entregue_em: '2026-12-15T10:00'})]), {entregues: ['b', 'c', 'a']});
});

test('pendente sem prazo tem grupo próprio', () => assert.deepEqual(grupos([item('a', null)]), {semPrazo: ['a']}));

test('resumo conta a semana, as atrasadas já fechadas e o que falta corrigir', () => {
  const naOrdem = l => l.sort((a, b) => a.quando < b.quando ? -1 : 1);       /* como a montagem entrega */
  const r = hojeResumo(naOrdem([item('a', '2026-12-22T23:59'), item('b', '2026-12-25T23:59'), item('c', '2027-02-01T10:00'),
    item('d', '2026-12-10T23:59'), item('e', '2026-12-11T23:59', {fecha: '2026-12-11T23:59'}), item('velha', '2025-01-10T23:59'),
    item('f', '2026-12-01T10:00', {situacao: 'entregue', entregue_em: '2026-11-30T10:00'}), item('g', '2025-05-01T10:00', {situacao: 'entregue'}),
    item('h', '2026-12-01T10:00', {situacao: 'corrigida'})]), agora);
  assert.deepEqual([r.proximos, r.atrasadas, r.fechadas, r.corrigir, r.corrigirAntigas, r.ultimo.id], [2, 2, 1, 1, 1, 'e']);
  assert.deepEqual(hojeResumo([], agora), {proximos: 0, atrasadas: 0, fechadas: 0, corrigir: 0, corrigirAntigas: 0, ultimo: null});
});

test('sem prazo, vale a data em que fecha; se fecha antes do prazo, também', () => {
  assert.deepEqual(grupos([item('prazo', '2026-12-24T12:00'), item('fecha', null, {fecha: '2026-12-23T23:59'}), item('antes', '2027-01-20T23:59', {fecha: '2026-12-26T23:59'}),
    item('longe', null, {fecha: '2027-02-01T10:00'}), item('fechou', null, {fecha: '2026-12-10T23:59'}), item('nada', null)]),
    {semana: ['fecha', 'prazo', 'antes'], depois: ['longe'], atrasadas: ['fechou'], semPrazo: ['nada']});
});

test('a linha diz quando fecha', () => {
  const linha = (quando, fecha, extra) => hojeLinha(item('a', quando, {fecha, titulo: 'T', url: '', ...extra}), agora);
  assert.match(linha(null, '2026-12-24T23:59'), /em 2 dias.*Fecha em 24\/12\/2026 23:59/s);
  assert.match(linha('2027-01-20T23:59', '2026-12-26T23:59'), /em 4 dias.*prazo 20\/01\/2027 23:59.*Fecha em 26\/12\/2026 23:59/s);
  assert.match(linha('2026-12-24T23:59', '2026-12-30T23:59'), /em 2 dias.*Fecha em 30\/12\/2026 23:59/s);
  assert.match(linha('2026-12-20T23:59', '2026-12-30T23:59'), /há 2 dias.*Fecha em 30\/12\/2026 23:59/s);
  assert.doesNotMatch(linha('2026-12-24T23:59', '2026-12-24T23:59'), /Fecha em/);
  assert.match(linha('2026-12-20T23:59', '2026-12-21T23:59'), /Não aceita mais entrega/);
});

test('não entregue com nota lançada: atrasada se ainda aceita, grupo próprio se fechou', () => {
  const zero = {situacao: 'nao_entregue'}, i = [item('semfim', '2026-12-10T23:59', zero), item('aberta', '2026-12-11T23:59', {...zero, fecha: '2026-12-30T23:59'}),
    item('fechada', '2026-12-12T23:59', {...zero, fecha: '2026-12-12T23:59'}), item('semdata', null, zero), item('velha', '2025-12-12T23:59', zero)];
  assert.deepEqual(grupos(i), {atrasadas: ['aberta', 'semfim', 'semdata'], naoEntregues: ['fechada'], antigas: ['velha']});
  assert.match(hojeLinha({...i[2], titulo: 'T'}, agora), /Não entregue, nota lançada/);
  assert.doesNotMatch(hojeLinha({...i[2], titulo: 'T'}, agora), /Corrigida|tag ok/);
});
