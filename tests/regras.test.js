const test = require('node:test');
const assert = require('node:assert');
const criarRegras = require('../web/regras.js');

const mat = (id, horas = 40) => ({ id, curto: id.toUpperCase(), horas });
const turma = (m, num, campus, slots, etapa = 1, extra = {}) => ({ m, turma: num, curso: 'C', campus, slots, etapa, obs: '', meia: false, ...extra });
const dados = (turmas, extra = {}) => ({ perfil: { campus: 'São Gabriel', turno: 'NOITE' }, materias: [mat('a'), mat('b')], turmas, limiteHoras: 750, horasComplementares: { exigidas: 83 },
  optativasHoras: { total: 320, feitas: 160 }, datas: { semestres: ['2027/1', '2027/2'], formatura: ['agosto de 2027', 'dezembro de 2027'] }, ...extra });
const est = (plano = {}, extra = {}) => ({ plano, disp: ['tarde', 'noite'], desde17: true, opts: [], sem: 1, ...extra });
const seg = h => [['seg', h]];

test('mesmo horário é choque', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('19:00')), turma('b', '2', 'São Gabriel', seg('19:00'))]));
  assert.equal(R.problema(R.turmas[0], R.turmas[1]), 'choque');
});

test('dois campi no mesmo dia só com horário livre no meio', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('17:10')), turma('b', '2', 'Coreu', seg('20:50')), turma('b', '3', 'Coreu', seg('19:00'))]));
  assert.equal(R.problema(R.turmas[0], R.turmas[1]), null);
  assert.equal(R.problema(R.turmas[0], R.turmas[2]), 'deslocamento');
});

test('resolver prefere ficar no campus e depois evitar 17:10', () => {
  const R = criarRegras(dados([
    turma('a', '1', 'Coreu', seg('19:00')), turma('a', '2', 'São Gabriel', seg('17:10')), turma('a', '3', 'São Gabriel', seg('20:50')),
    turma('b', '4', 'São Gabriel', [['ter', '19:00']])]));
  assert.deepEqual(R.resolver(['a', 'b'], est()).map(g => g.find(t => t.m === 'a').turma), ['3', '2', '1']);
});

test('sem 17:10, sábado e meia turma ficam fora da busca', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('17:10')), turma('a', '2', 'São Gabriel', [['sab', '19:00']]),
    turma('a', '3', 'São Gabriel', seg('20:50'), 1, { meia: true }), turma('b', '4', 'São Gabriel', seg('19:00'))]));
  assert.equal(R.resolver(['a', 'b'], est({}, { disp: ['noite'] })).length, 0);
  assert.equal(R.resolver(['a', 'b'], est()).length, 1);
});

test('turma que sumiu depois da atualização vira matéria faltando', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('19:00'))]));
  const v = R.veredito(est({ a: { sem: 1, key: R.turmas[0].key }, b: { sem: 1, key: 'b|sumiu|C' } }));
  assert.equal(v.tipo, 'aviso');
  assert.match(v.t, /Falta só B/);
});

test('sugestão usa um semestre quando dá e dois quando não dá', () => {
  const um = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('19:00')), turma('b', '2', 'São Gabriel', seg('20:50'))]));
  assert.deepEqual(Object.values(um.sugestao(est())).map(p => p.sem), [1, 1]);
  const dois = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('19:00')), turma('b', '2', 'São Gabriel', seg('19:00'))]));
  assert.deepEqual(Object.values(dois.sugestao(est())).map(p => p.sem).sort(), [1, 2]);
  assert.match(dois.veredito(est(dois.sugestao(est()))).t, /dezembro/);
});

for (const [nome, extra, slots] of [['meia turma', { meia: true }, seg('20:50')], ['aula de manhã', {}, seg('08:50')], ['sábado', {}, [['sab', '19:00']]]]) {
  test(`escolha manual com ${nome} não dá resposta verde`, () => {
    const R = criarRegras(dados([turma('a', '1', 'São Gabriel', slots, 1, extra), turma('b', '2', 'São Gabriel', [['ter', '19:00']])]));
    const v = R.veredito(est(Object.fromEntries(R.turmas.map(t => [t.m, { sem: 1, key: t.key }]))));
    assert.notEqual(v.tipo, 'ok');
    assert.doesNotMatch(v.t, /se forma/);
    assert.equal(R.podeEscolher(R.turmas[0], est()), 'meia' in extra);
  });
}

test('a melhor grade não se perde quando há muitas combinações', () => {
  const horas = ['19:00', '20:50'], dias = ['seg', 'ter', 'qua', 'qui', 'sex'];
  const muitas = [];
  for (const d of dias) for (const h of horas) for (const c of ['Coreu1', 'Coreu2', 'Coreu3', 'Coreu4']) muitas.push(turma('a', `${d}${h}${c}`, 'São Gabriel', [[d, h]], 2), turma('b', `${d}${h}${c}b`, 'São Gabriel', [[d, h]], 2));
  muitas.forEach((t, i) => t.campus = `C${i}`);
  const R = criarRegras(dados([...muitas, turma('a', 'zz', 'São Gabriel', [['seg', '19:00']], 2), turma('b', 'zz', 'São Gabriel', [['ter', '19:00']], 2)]));
  assert.deepEqual(R.resolver(['a', 'b'], est())[0].map(t => t.turma), ['zz', 'zz']);
});

test('horários padrão seguem o turno', () => {
  for (const [turno, esperado] of [['NOITE', ['tarde', 'noite']], ['MANHA', ['manha']], ['TARDE', ['tarde']], ['', ['manha', 'tarde', 'noite']]])
    assert.deepEqual(criarRegras(dados([], { perfil: { turno } })).dispPadrao(), esperado);
});

test('quem estuda de manhã recebe grade de manhã', () => {
  const R = criarRegras(dados([turma('a', '1', 'Betim', seg('07:00')), turma('b', '2', 'Betim', seg('19:00')), turma('b', '3', 'Betim', seg('08:50'))], { perfil: { campus: 'Betim', turno: 'MANHA' } }));
  const e = est({}, { disp: R.dispPadrao() });
  e.plano = R.sugestao(e);
  assert.deepEqual(Object.values(e.plano).map(p => p.key.split('|')[1]).sort(), ['1', '3']);
  assert.equal(R.veredito(e).tipo, 'ok');
});

test('aulas que começam com menos de 50 minutos de diferença chocam', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('07:50')), turma('b', '2', 'São Gabriel', seg('08:30')), turma('a', '3', 'São Gabriel', seg('19:00')), turma('b', '4', 'São Gabriel', seg('19:50'))]));
  assert.equal(R.problema(R.turmas[0], R.turmas[1]), 'choque');
  assert.equal(R.problema(R.turmas[2], R.turmas[3]), null);
});

test('troca de campus de manhã também pede um horário livre', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', [['seg', '07:00'], ['seg', '07:50']]), turma('b', '2', 'Coreu', seg('10:40')), turma('b', '3', 'Coreu', seg('08:50'))]));
  assert.equal(R.problema(R.turmas[0], R.turmas[1]), null);
  assert.equal(R.problema(R.turmas[0], R.turmas[2]), 'deslocamento');
});

test('o campus preferido é o do aluno', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('19:00')), turma('a', '2', 'Betim', seg('20:50')), turma('b', '3', 'Betim', [['ter', '19:00']])], { perfil: { campus: 'Betim', turno: 'NOITE' } }));
  assert.equal(R.resolver(['a', 'b'], est())[0].find(t => t.m === 'a').turma, '2');
});

test('com muita matéria pela frente, planeja o semestre e não promete formatura', () => {
  const materias = Array.from({ length: 30 }, (_, i) => mat(`m${i}`, 80));
  const turmas = materias.slice(0, 20).map((m, i) => turma(m.id, String(i), 'São Gabriel', [[['seg', 'ter', 'qua', 'qui', 'sex'][i % 5], ['19:00', '20:50', '17:10', '19:50'][Math.floor(i / 5)]]]));
  const R = criarRegras(dados(turmas, { materias, limiteHoras: 400 }));
  assert.equal(R.longe, true);
  assert.deepEqual(R.divisoes(est()), []);
  const e = est(); e.plano = R.sugestao(e);
  assert.equal(Object.keys(e.plano).length, 5);
  const v = R.veredito(e);
  assert.equal(v.tipo, 'ok');
  assert.doesNotMatch(v.t + v.s, /se forma/);
  assert.match(v.s, /25 matérias/);
});

test('matéria sem turma neste semestre é dita, e as outras entram', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('19:00'))]));
  const e = est(); e.plano = R.sugestao(e);
  assert.deepEqual(Object.keys(e.plano), ['a']);
  assert.match(R.veredito(e).s, /B não tem turma/);
});

const vagas = n => ({ optativasHoras: { total: n * 80, feitas: 0, porVaga: 80 } });
const grandes = [mat('a', 80), mat('b', 80)];
const duas = [turma('a', '1', 'São Gabriel', seg('19:00')), turma('b', '2', 'São Gabriel', seg('20:50'))];
const comTudo = R => { const e = est(); e.plano = R.sugestao(e); return e; };

test('optativas que não cabem no semestre empurram a formatura para dezembro', () => {
  const R = criarRegras(dados(duas, { materias: grandes, limiteHoras: 200, ...vagas(1) }));
  assert.match(R.veredito(comTudo(R)).t, /dezembro/);
  assert.equal(R.cabeEmUm, false);
  const folgado = criarRegras(dados(duas, { materias: grandes, ...vagas(1) }));
  assert.match(folgado.veredito(comTudo(folgado)).t, /agosto/);
});

test('optativas demais para dois semestres não prometem formatura', () => {
  for (const extra of [{ materias: grandes, limiteHoras: 200, ...vagas(8) }, { materias: [], ...vagas(25) }]) {
    const R = criarRegras(dados(duas, extra));
    assert.equal(R.longe, true);
    const v = R.veredito(comTudo(R));
    assert.doesNotMatch(v.t + v.s, /se forma/);
  }
});

test('optativas escolhidas que não cabem em 2027/1 ficam em 2027/2', () => {
  const R = criarRegras(dados(duas, { materias: grandes, limiteHoras: 320, ...vagas(3) }));
  const e = comTudo(R); e.opts = ['x', 'y', 'z'];
  assert.deepEqual([R.horas(e, 1), R.horas(e, 2)], [320, 80]);
  assert.equal(R.veredito(e).tipo, 'ok');
});

test('o segundo semestre também respeita o limite', () => {
  const R = criarRegras(dados(duas, { materias: grandes, limiteHoras: 100 }));
  const v = R.veredito(est({ a: { sem: 2, key: R.turmas[0].key }, b: { sem: 2, key: R.turmas[1].key } }));
  assert.equal(v.tipo, 'erro');
});

test('quando não falta matéria nem optativa, não há o que pedir', () => {
  const v = criarRegras(dados([], { materias: [], ...vagas(0) })).veredito(est());
  assert.doesNotMatch(v.t, /se forma/);
  assert.match(v.t, /nada para matricular/);
});

const muitas = (n, ops, semOferta = 0) => {
  const materias = Array.from({ length: n }, (_, i) => mat(`m${i}`, 40));
  const dias = ['seg', 'ter', 'qua', 'qui', 'sex'];
  const turmas = materias.slice(semOferta).flatMap((m, i) => Array.from({ length: ops }, (_, k) =>
    turma(m.id, `${i}-${k}`, k % 2 ? 'Coreu' : 'São Gabriel', [[dias[(i + k) % 5], ['17:10', '19:00', '20:50'][(i * 2 + k) % 3]]])));
  return criarRegras(dados(turmas, { materias }));
};
for (const [nome, R] of [['uma matéria sem turma', muitas(12, 8, 1)], ['doze matérias com oito turmas', muitas(12, 8)], ['matérias que não se encaixam', muitas(12, 3)]]) {
  test(`não trava com ${nome}`, () => {
    const t = process.cpuUsage();        // tempo de processador: a máquina ocupada não derruba o teste
    R.sugestao(est()); R.resolver(R.turmas.map(x => x.m).filter((m, i, l) => l.indexOf(m) === i), est()); R.divisoes(est());
    const ms = process.cpuUsage(t).user / 1000;
    assert.ok(ms < 4000, `${ms} ms`);
  });
}

test('turma sem horário publicado entra, mas com aviso', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', []), turma('b', '2', 'São Gabriel', seg('19:00'))]));
  const e = comTudo(R);
  assert.equal(Object.keys(e.plano).length, 2);
  const v = R.veredito(e);
  assert.equal(v.tipo, 'aviso');
  assert.match(v.t, /horário/);
  assert.equal(R.horario(R.turmas[0]), 'Sem horário publicado');
});

test('tarde inclui 17:10, e dá para aceitar só a partir dele', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('14:20')), turma('a', '2', 'São Gabriel', seg('17:10'))]));
  assert.deepEqual(R.BLOCOS.map(b => b[0]), ['manha', 'tarde', 'noite']);
  assert.deepEqual(R.opcoes('a', est()).map(t => t.turma), ['2']);
  assert.deepEqual(R.opcoes('a', est({}, { desde17: false })).map(t => t.turma), ['1', '2']);
  assert.equal(R.desde17Padrao(), true);
});

const eletivas = [{ nome: 'Curta', horas: 40, turmas: [] }, { nome: 'Longa', horas: 80, turmas: [] }, { nome: 'Sem carga', horas: null, turmas: [] },
  { nome: 'Presencial', horas: 80, turmas: [{ turma: '9', slots: seg('19:00') }] }];

test('optativas contam pela carga de cada uma', () => {
  const R = criarRegras(dados(duas, { materias: grandes, optativas: eletivas, ...vagas(2) }));
  const e = comTudo(R); e.opts = ['Curta', 'Longa'];
  assert.equal(R.horas(e, 1), 80 + 80 + 120);
  assert.equal(R.faltamOptativas(e), 40);
  assert.match(R.veredito(e).s, /40h de optativas/);
  assert.equal(R.cargaDe('Sem carga'), 80);
});

test('optativa presencial aparece na grade e acusa choque', () => {
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('19:00')), turma('b', '2', 'São Gabriel', seg('20:50'))], { materias: grandes, optativas: eletivas, ...vagas(1) }));
  const e = comTudo(R); e.opts = ['Presencial'];
  assert.equal(R.optativasNaGrade(e)[0].conflito.m, 'a');
  assert.equal(R.veredito(e).tipo, 'erro');
});

test('hora livre picada entre os semestres não vira vaga de optativa', () => {
  /* sobram 120h num semestre e 40h no outro: cabe uma optativa de 80h, não duas */
  const R = criarRegras(dados([turma('a', '1', 'São Gabriel', seg('19:00')), turma('b', '2', 'São Gabriel', seg('20:50'))], { materias: [mat('a', 630), mat('b', 710)], ...vagas(2) }));
  const v = R.veredito(comTudo(R));
  assert.equal(v.tipo, 'aviso');
  assert.match(v.t, /não cabem/);
});
