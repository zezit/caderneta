const test = require('node:test');
const assert = require('node:assert');
const { notasPrecisa, notasAtraso, notasVeredito } = require('../web/telas/notas.js');

const p = (distribuidos, obtidos, semNota) => ({ distribuidos, obtidos, semNota });
const curso = (...a) => ({ comPesos: false, grupos: [], pontos: p(...a) });

test('diz o mínimo nos pontos que ainda não têm nota', () => {
  assert.deepEqual(notasPrecisa(curso(100, 44.5, 45)),
    { obtidos: 44.5, semNota: 45, total: 100, minimo: 15.5, pct: 34.45, firme: true, parcial: false, estado: 'precisa' });
});
test('já passou, inclusive com 60 exatos e soma de decimais', () => {
  assert.equal(notasPrecisa(curso(100, 60, 40)).estado, 'passou');
  assert.equal(notasPrecisa(curso(100, 59.9 + 0.1, 0)).minimo, 0);
  assert.equal(notasPrecisa(curso(100, 59.99, 40)).minimo, 0.01);
});
test('não alcança só com 100 pontos no Canvas e nada que mude a conta', () => {
  assert.equal(notasPrecisa(curso(100, 38.5, 0)).estado, 'nao_da');
  assert.equal(notasPrecisa(curso(100, 30, 29.99)).estado, 'nao_da');
  assert.equal(notasPrecisa(curso(100, 30, 30)).estado, 'precisa');
  assert.equal(notasPrecisa(curso(80, 30, 0)).estado, 'incompleto');
  assert.equal(notasPrecisa({ ...curso(100, 30, 20), grupos: [{ descarta: 1, pontos: p(100, 30, 20) }] }).estado, 'incompleto');
});
test('conta parcial quando os pontos não somam 100, para menos e para mais', () => {
  assert.deepEqual([curso(25, 22, 0), curso(150, 70, 0), curso(100, 0, 100)].map(c => notasPrecisa(c).parcial), [true, true, false]);
  assert.deepEqual([curso(0, 0, 0), curso(130, 90, 0), curso(194, 40, 0)].map(c => notasPrecisa(c).estado), ['sem_pontos', 'acima', 'acima']);
});
test('com pesos, cada grupo vale o peso dele e a conta nunca é definitiva', () => {
  const c = { comPesos: true, atividades: [], pontos: p(30, 6, 15), grupos: [
    { peso: 60, pontos: p(20, 6, 10) }, { peso: 40, pontos: p(10, 0, 5) }, { peso: 0, pontos: p(5, 5, 0) }] };
  const r = notasPrecisa(c);
  assert.deepEqual([r.total, r.obtidos, r.semNota, r.minimo, r.estado, r.parcial], [100, 18, 50, 42, 'precisa', true]);
  c.grupos[1].pontos = p(0, 0, 0);
  assert.deepEqual([notasPrecisa(c).total, notasPrecisa(c).estado], [60, 'incompleto']);
});
test('atraso em palavras', () => {
  assert.deepEqual([0, 1, 59, 60, 1590, 2880].map(notasAtraso), ['', '1 min', '59 min', '1h', '1 dia', '2 dias']);
});
/* o quadro e a frase saem do mesmo lugar */
const frase = (c, atividades = []) => { c = { ...c, atividades }; return notasVeredito(c, notasPrecisa(c)); };
const tudo = v => [v.quadro, v.legenda, v.t, v.s].join(' | ');

test('cem pontos no Canvas: passou, precisa ou não alcança', () => {
  assert.deepEqual([frase(curso(100, 70, 30)).tipo, frase(curso(100, 70, 30)).quadro], ['ok', 'Nada']);
  assert.equal(frase(curso(100, 44.5, 45)).quadro, '15,5 de 45');
  const v = frase(curso(100, 59, 0.5));
  assert.deepEqual([v.tipo, v.quadro], ['erro', 'Não alcança']);
  assert.match(v.t, /não dá mais/);
  assert.match(v.s, /^Falta 1 ponto e o que está sem nota vale 0,5\./);
});
test('menos de 100 publicados: diz o que falta e o que ainda não saiu', () => {
  const v = frase(curso(30, 28, 0));
  assert.deepEqual([v.tipo, v.quadro, v.legenda, v.t], ['aviso', 'Faltam 32', '70 ainda não publicados', 'Faltam 32 pontos; 70 ainda não foram publicados no Canvas.']);
  assert.match(frase(curso(50, 20, 10)).s, /10 pontos ainda não têm nota/);
  assert.match(frase(curso(99, 20, 10)).t, /; 1 ainda não foi publicado no Canvas/);
  assert.doesNotMatch(tudo(v), /[Nn]ão alcança|não dá/);
});
test('a dispensada é citada e não conta como não publicada', () => {
  const d = (valor, extra) => ({ situacao: 'dispensada', conta: false, valor, ...extra });
  const v = frase(curso(90, 50, 0), [d(10)]);
  assert.equal(v.t, 'Faltam 10 pontos para chegar a 60.');
  assert.match(v.s, /1 atividade dispensada, valendo 10 pontos, fica fora desta conta/);
  assert.match(frase(curso(60, 50, 0), [d(10)]).t, /; 30 ainda não foram publicados/);
  assert.match(frase(curso(90, 50, 0), [d(10, { omitida: true })]).t, /; 10 ainda não foram publicados/);
});
test('sem nenhum ponto, o quadro e a frase dizem o mesmo', () => {
  const v = frase(curso(0, 0, 0));
  assert.deepEqual([v.quadro, v.t, v.tipo], ['Ainda não dá para calcular', 'Ainda não dá para calcular.', 'aviso']);
});
test('acima de 100 mostra os pontos e pede para conferir, tenha ou não 60', () => {
  for (const [total, obtidos] of [[130, 95], [194, 120], [194, 40]]) {
    const v = frase(curso(total, obtidos, 0));
    assert.deepEqual([v.tipo, v.quadro, v.legenda], ['aviso', `${obtidos} de ${total}`, 'Confira o que vale']);
    assert.match(v.s, new RegExp(`soma ${total} pontos, e não 100`));
    assert.doesNotMatch(tudo(v), /Nada|passou|[Nn]ão alcança|não dá/);
  }
});
test('com pesos fala só do que já foi publicado', () => {
  const c = { comPesos: true, pontos: p(20, 15, 0), grupos: [{ peso: 60, pontos: p(10, 10, 0) }, { peso: 40, pontos: p(10, 5, 0) }] };
  const v = frase(c);
  assert.deepEqual([v.tipo, v.quadro, v.t], ['aviso', 'Nada por enquanto', 'Contando só as atividades já publicadas, você chega a 80.']);
  assert.doesNotMatch(tudo(v), /passou/);
  c.grupos[0].pontos = p(10, 1, 0);
  assert.deepEqual([frase(c).tipo, frase(c).quadro], ['aviso', 'Faltam 34']);
  assert.match(frase(c).t, /^Contando só as atividades já publicadas, faltam 34 pontos/);
});
test('reavaliação com nota e regular abaixo de 60 manda conferir no SGA', () => {
  const re = nota => ({ reavaliacao: true, conta: false, situacao: nota == null ? 'sem_nota' : 'avaliada', nota, valor: 30 });
  const v = frase(curso(100, 45, 0), [re(20)]);
  assert.deepEqual([v.tipo, v.quadro, v.t], ['aviso', 'Confira no SGA', 'Reavaliação lançada: confira no SGA.']);
  assert.match(v.s, /somam 45 pontos.*Reavaliação: 20 de 30/);
  assert.doesNotMatch(tudo(v), /[Nn]ão alcança|não dá/);
  assert.equal(frase(curso(100, 45, 0), [re(null)]).tipo, 'erro');
  assert.equal(frase(curso(100, 70, 0), [re(20)]).tipo, 'ok');
});

test('percentual sai dos pontos mostrados, sem a reavaliação que o Canvas inclui', () => {
  const { notasPercentual } = require('../web/telas/notas.js');
  const c = (pontos, extra) => ({ media: 62.74, comPesos: false, grupos: [], pontos, ...extra });
  assert.equal(notasPercentual(c({ distribuidos: 100, obtidos: 81.56, semNota: 0 })), 81.56);
  assert.equal(notasPercentual(c({ distribuidos: 100, obtidos: 30, semNota: 60 })), 75);
  assert.equal(notasPercentual(c({ distribuidos: 50, obtidos: 0, semNota: 50 })), null);
  assert.equal(notasPercentual(c({ distribuidos: 100, obtidos: 80, semNota: 0 }, { comPesos: true })), 62.74);
});

/* ---------- Canvas e SGA juntos ---------- */
const { notasMaterias } = require('../web/telas/notas.js');
const c = (id, nome, semestre) => ({ id, nome, semestre }), d = (nome, turma, ano = 2026, semestre = ano && 2) => ({ nome, turma, ano, semestre });
const juntas = (cursos, disciplinas) => notasMaterias({ cursos }, { disciplinas }).map(m => [m.nome, m.semestre, m.id, m.faltas.map(f => f.turma)]);

test('a matéria casa pelo nome, sem acento nem maiúscula, e no semestre certo', () => {
  assert.deepEqual(juntas([c(2, 'Acústica I', '2026/2'), c(1, 'Acústica I', '2025/2')], [d('ACUSTICA  I', '1.1')]),
    [['Acústica I', '2026/2', '2', ['1.1']], ['Acústica I', '2025/2', '1', []]]);
});
test('sem o semestre no SGA, vale o das outras matérias em curso e nunca o de quem já cursou antes', () => {
  assert.deepEqual(juntas([c(1, 'Redes', '2025/2')], [d('Redes', '1.1', null), d('Outra', '1.2')]),
    [['Outra', '2026/2', 'sga-1.2', ['1.2']], ['Redes', '2026/2', 'sga-1.1', ['1.1']], ['Redes', '2025/2', '1', []]]);
  assert.deepEqual(juntas([c(1, 'Redes', '2026/2')], [d('Redes', '1.1', null)]), [['Redes', '2026/2', '1', ['1.1']]]);
});
test('teoria e laboratório com o mesmo nome ficam na mesma matéria', () => {
  assert.deepEqual(juntas([c(1, 'Física', '2026/2')], [d('Física', '1.1'), d('Física', '1.2')]), [['Física', '2026/2', '1', ['1.1', '1.2']]]);
});
test('uma fonte que falta não esconde a outra', () => {
  assert.equal(notasMaterias(null, { disciplinas: [d('Redes', '1.1')] }).length, 1);
  assert.equal(notasMaterias({ cursos: [c(1, 'Redes', '2026/2')] }, null).length, 1);
  assert.deepEqual(notasMaterias(null, null), []);
});
