const test = require('node:test');
const assert = require('node:assert');
const { provasIcs, provasPeriodo, provasSemanas, provasNoDia, provasMesMaisPerto, provasQueVem } = require('../web/telas/provas.js');

const agora = new Date(Date.UTC(2026, 11, 22, 13, 5, 9));
const ev = (id, inicio, extra = {}) => ({id, tipo: 'entrega', titulo: 'Lista 1', curso: 'Cálculo', semestre: '2026/2', inicio, fim: null, diaInteiro: false, prazo: true, soFecha: false,
  abre: null, local: null, valor: null, tempoMin: null, tentativas: null, situacao: 'pendente', url: '', ...extra});
const linhas = (...eventos) => provasIcs(eventos, agora).replace(/\r\n /g, '').split('\r\n');
const campo = (nome, ...eventos) => linhas(...eventos).filter(l => l.startsWith(nome)).at(-1);

test('arquivo .ics: estrutura, CRLF e fuso', () => {
  const t = provasIcs([ev('tarefa-1', '2026-12-22T23:59')], agora);
  assert.ok(t.startsWith('BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:') && t.endsWith('END:VEVENT\r\nEND:VCALENDAR\r\n'));
  assert.ok(!/[^\r]\n|\r[^\n]/.test(t));
  assert.match(t, /BEGIN:VTIMEZONE\r\nTZID:America\/Sao_Paulo\r\nBEGIN:STANDARD\r\nDTSTART:19700101T000000\r\nTZOFFSETFROM:-0300\r\nTZOFFSETTO:-0300\r\nTZNAME:-03\r\nEND:STANDARD\r\nEND:VTIMEZONE\r\n/);
  assert.equal(campo('UID', ev('tarefa-1', '2026-12-22T23:59')), 'UID:tarefa-1@pucminas.instructure.com');
  assert.equal(campo('DTSTAMP', ev('tarefa-1', '2026-12-22T23:59')), 'DTSTAMP:20261222T130509Z');
  assert.equal(provasIcs([ev('a', '2026-12-22')], agora), provasIcs([ev('a', '2026-12-22')], agora));
});

test('entrega termina no prazo, mesmo quando começa no dia anterior', () => {
  const de = quando => ['DTSTART', 'DTEND'].map(c => campo(c, ev('a', quando)));
  assert.deepEqual(de('2026-12-22T23:59'), ['DTSTART;TZID=America/Sao_Paulo:20261222T232900', 'DTEND;TZID=America/Sao_Paulo:20261222T235900']);
  assert.deepEqual(de('2027-01-01T00:00'), ['DTSTART;TZID=America/Sao_Paulo:20261231T233000', 'DTEND;TZID=America/Sao_Paulo:20270101T000000']);
});

test('dia inteiro, período e evento sem fim', () => {
  const dia = ev('a', '2026-12-31', {diaInteiro: true}), periodo = ev('b', '2026-12-22T19:00', {fim: '2026-12-22T20:40', tipo: 'prova', prazo: false}), ponto = ev('c', '2026-12-22T19:00', {tipo: 'evento', prazo: false});
  assert.deepEqual([campo('DTSTART', dia), campo('DTEND', dia)], ['DTSTART;VALUE=DATE:20261231', 'DTEND;VALUE=DATE:20270101']);
  assert.deepEqual([campo('DTSTART', periodo), campo('DTEND', periodo)], ['DTSTART;TZID=America/Sao_Paulo:20261222T190000', 'DTEND;TZID=America/Sao_Paulo:20261222T204000']);
  for (const e of [ponto, {...ponto, tipo: 'prova'}]) assert.deepEqual(linhas(e).filter(l => /^DT(START;TZID|END)/.test(l)), ['DTSTART;TZID=America/Sao_Paulo:20261222T190000']);
});

test('texto escapado e título que diz o que é', () => {
  assert.equal(campo('SUMMARY', ev('a', '2026-12-22', {titulo: 'A, b; c\\d\r\ne\u0007'})), 'SUMMARY:Entrega: A\\, b\\; c\\\\d\\ne (Cálculo)');
  assert.equal(campo('SUMMARY', ev('a', '2026-12-22', {titulo: 'Prova 1', tipo: 'prova', curso: null})), 'SUMMARY:Prova 1');
  assert.equal(campo('LOCATION', ev('a', '2026-12-22', {local: 'Prédio 3, sala 2'})), 'LOCATION:Prédio 3\\, sala 2');
  assert.ok(!linhas(ev('a', '2026-12-22')).some(l => l.startsWith('LOCATION') || l.startsWith('URL')));
  assert.equal(campo('URL', ev('a', '2026-12-22', {url: 'https://x.test/a?b=1,2'})), 'URL:https://x.test/a?b=1,2');
  assert.ok(!linhas(ev('a', '2026-12-22', {url: 'javascript:x'})).some(l => l.startsWith('URL')));
});

test('linhas têm até 75 octetos e não cortam letra ao meio', () => {
  const titulo = 'Avaliação de integrações 📐 '.repeat(12).trim(), t = provasIcs([ev('a', '2026-12-22', {titulo})], agora);
  const tamanhos = t.split('\r\n').map(l => Buffer.byteLength(l));
  assert.ok(Math.max(...tamanhos) <= 75 && Math.max(...tamanhos) >= 72);
  assert.ok(!t.includes('\ufffd') && t.replace(/\r\n /g, '').includes(`Entrega: ${titulo} (Cálculo)`));
});

test('dias de um evento e grade do mês', () => {
  assert.deepEqual(provasPeriodo(ev('a', '2026-12-07T10:00', {fim: '2026-12-09T18:00'})), ['2026-12-07', '2026-12-09']);
  assert.deepEqual(provasPeriodo(ev('a', '2026-12-07T22:00', {fim: '2026-12-08T00:00'})), ['2026-12-07', '2026-12-07']);      /* acaba à meia-noite: não ocupa o dia seguinte */
  const l = [ev('longo', '2026-11-30T10:00', {fim: '2026-12-02T18:00'}), ev('b', '2026-12-02')];
  assert.deepEqual(['2026-12-01', '2026-12-02', '2026-12-03'].map(d => provasNoDia(l, d).map(e => e.id)), [['longo'], ['longo', 'b'], []]);
  const s = provasSemanas('2026-12');
  assert.deepEqual([s.length, s[0][0], s[0][2], s.at(-1)], [5, null, '2026-12-01', ['2026-12-27', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', null, null]]);
  assert.equal(provasSemanas('2028-02').flat().filter(Boolean).length, 29);
});

test('mês mais perto com evento: no empate, o que vem', () => {
  const l = [ev('a', '2026-09-10'), ev('b', '2027-03-01')];
  assert.equal(provasMesMaisPerto(l, '2026-12'), '2027-03');
  assert.equal(provasMesMaisPerto(l, '2026-11'), '2026-09');
  assert.equal(provasMesMaisPerto([], '2026-11'), null);
});

test('só o que vem: conta até o fim do evento e o dia inteiro de hoje', () => {
  const tarde = new Date(2026, 11, 22, 19, 30);
  assert.deepEqual(provasQueVem([ev('ontem', '2026-12-21', {diaInteiro: true}), ev('hoje', '2026-12-22', {diaInteiro: true}), ev('acabou', '2026-12-22T19:29'),
    ev('agora', '2026-12-22T19:00', {fim: '2026-12-22T20:40'}), ev('depois', '2026-12-22T19:30')], tarde).map(e => e.id), ['hoje', 'agora', 'depois']);
});
