const test = require('node:test');
const assert = require('node:assert');
const Tabela = require('../web/tabela.js');

const colunas = [{ id: 'materia', valor: l => l.m }, { id: 'dia', valor: l => l.dias }, { id: 'turma', valor: l => l.t }];
const linhas = [{ m: 'Acústica', dias: ['Seg'], t: '10' }, { m: 'Botânica', dias: ['Qua', 'Sex'], t: '9' }, { m: 'Acústica', dias: ['Sex'], t: '100' }];
const ids = r => r.map(l => l.t);
const estado = (filtros = {}, ordem = null) => ({ filtros, ordem });

test('pesquisa na coluna ignora acento e maiúscula', () => {
  assert.deepEqual(ids(Tabela.aplicar(colunas, linhas, estado({ materia: { texto: 'acustica' } }))), ['10', '100']);
});
test('valores marcados e colunas diferentes se somam', () => {
  assert.deepEqual(ids(Tabela.aplicar(colunas, linhas, estado({ dia: { marcados: ['Sex'] }, materia: { marcados: ['Acústica'] } }))), ['100']);
});
test('ordena números como números, nos dois sentidos', () => {
  assert.deepEqual(ids(Tabela.aplicar(colunas, linhas, estado({}, { col: 'turma', dir: 1 }))), ['9', '10', '100']);
  assert.deepEqual(ids(Tabela.aplicar(colunas, linhas, estado({}, { col: 'turma', dir: -1 }))), ['100', '10', '9']);
});
test('as opções de uma coluna contam só o que os outros filtros deixam, e mantêm o que está marcado', () => {
  assert.deepEqual(Tabela.opcoes(colunas, 'dia', linhas, estado({ materia: { marcados: ['Acústica'] }, dia: { marcados: ['Qua'] } })), [['Qua', 0], ['Seg', 1], ['Sex', 1]]);
});

test('números com decimal ordenam pelo valor', () => {
  const col = { id: 'n', valor: l => l.n };
  const r = Tabela.aplicar([col], ['8.5', '8.25', '12', '17.5', '17.25', '8,75', '-1'].map(n => ({ n })), { filtros: {}, ordem: { col: 'n', dir: 1 } });
  assert.deepEqual(r.map(l => l.n), ['-1', '8.25', '8.5', '8,75', '12', '17.25', '17.5']);
});
