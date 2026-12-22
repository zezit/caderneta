const test = require('node:test');
const assert = require('node:assert');
const { faltasConta, faltasDia, faltasSituacao } = require('../web/telas/faltas.js');

const conta = (aulas, faltas) => { const c = faltasConta(aulas, faltas); return [c.limite, c.resta, c.estado]; };

test('faltas: limite de 25% das aulas', () => {
  assert.deepEqual(conta(80, 0), [20, 20, 'tranquila']);
  assert.deepEqual(conta(80, 13), [20, 7, 'tranquila']);
  assert.deepEqual(conta(80, 14), [20, 6, 'atencao']);          // 70% do limite
  assert.deepEqual(conta(80, 19), [20, 1, 'atencao']);
  assert.deepEqual(conta(80, 20), [20, 0, 'limite']);           // exatamente 25%
  assert.deepEqual(conta(80, 21), [20, -1, 'estourou']);        // uma acima
});
test('faltas: 25% que não dá número inteiro', () => {
  assert.deepEqual(conta(82, 20), [20, 0, 'limite']);           // 24,4%, mas a próxima passa
  assert.deepEqual(conta(82, 21), [20, -1, 'estourou']);
});
test('faltas: sem aulas apuradas não há conta', () => {
  assert.deepEqual(conta(0, 0), [0, 0, 'sem-aulas']);
  assert.deepEqual(conta(0, 2), [0, 0, 'sem-aulas']);
});

const situacao = (aulas, faltas) => { const s = faltasSituacao({ aulas, faltas }); return [s.tag[1], s.texto]; };
test('faltas: acima do limite diz o limite, quanto passou e que vale o SGA', () => {
  assert.deepEqual(situacao(40, 14), ['Passou do limite', 'São 4 faltas acima do limite de 10 (25% das aulas). A situação oficial é a do SGA.']);
  assert.match(situacao(80, 21)[1], /^É 1 falta acima do limite de 20/);
});
test('faltas: total que não é carga típica conta como parcial', () => {
  assert.deepEqual([20, 40, 60, 80, 100].map(n => faltasConta(n, 0).parcial), [false, false, false, false, false]);
  assert.deepEqual([0, 14, 39, 82].map(n => faltasConta(n, 0).parcial), [false, true, true, true]);
  for (const faltas of [3, 4]) {                                    // no limite e uma acima de 25% de 14
    const [tag, texto] = situacao(14, faltas);
    assert.equal(tag, 'Parcial');
    assert.match(texto, /^Contando só as aulas já lançadas/);
  }
  assert.deepEqual(situacao(14, 1), ['Tranquilo', 'Contando só as aulas já lançadas, ainda pode faltar 2 aulas.']);
});

test('dia da semana sai da data, sem depender do fuso', () => assert.equal(faltasDia('2026-08-11'), 'ter'));
