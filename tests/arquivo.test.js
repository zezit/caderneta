const test = require('node:test');
const assert = require('node:assert');
const { ARQUIVO_ESTADO, arquivoBaixar, arquivoTamanho, arquivoPendentes, arquivoTotais, arquivoBlocos, arquivoRotulo, arquivoRecusa, arquivoFechados, arquivoNumero, arquivoData } = require('../web/telas/arquivo.js');
const Tabela = require('../web/tabela.js');

const arq = (id, tamanho = 1024, bloqueado = false) => ({id, tamanho, bloqueado});

test('tamanho em unidade legível', () => {
  assert.deepEqual([0, 300, 1024, 245760, 1048575, 1048576, 1572864, 1610612736].map(arquivoTamanho),
    ['0 bytes', '300 bytes', '1 KB', '240 KB', '1 MB', '1 MB', '1,5 MB', '1,5 GB']);
  assert.equal(arquivoTamanho(null), 'Não informado');
});

test('baixar todos pula o que está bloqueado ou já foi baixado', () => {
  const l = [arq(1, 1048576), arq(2, 500, true), arq(3, null), arq(4, 2097152)];
  assert.deepEqual(arquivoPendentes(l, {}), {ids: [1, 3, 4], bytes: 3145728, semTamanho: 1});
  assert.deepEqual(arquivoPendentes(l, {1: {nome: 'a', tamanho: 1}, 3: {}}), {ids: [4], bytes: 2097152, semTamanho: 0});
  assert.deepEqual(arquivoPendentes(l, null).ids, [1, 3, 4]);
  assert.deepEqual(arquivoPendentes([arq(1, 10), arq(1, 10)], {}), {ids: [1], bytes: 10, semTamanho: 0});      /* mesmo arquivo em dois cursos */
});

test('rótulo do botão diz quantos e quanto', () => {
  assert.equal(arquivoRotulo({ids: [1, 2], bytes: 1048576, semTamanho: 0}, 'Baixar todos deste curso'), 'Baixar todos deste curso (2 arquivos, 1 MB)');
  assert.equal(arquivoRotulo({ids: [1, 2], bytes: 1048576, semTamanho: 1}, 'Baixar todos deste curso'), 'Baixar todos deste curso (2 arquivos, mais de 1 MB)');
  assert.equal(arquivoRotulo({ids: [1], bytes: 0, semTamanho: 1}, 'Baixar todos deste curso'), 'Baixar todos deste curso (1 arquivo, tamanho não informado)');
});

test('pedidos de no máximo 200', () => {
  const ids = Array.from({length: 401}, (_, i) => i + 1);
  assert.deepEqual(arquivoBlocos(ids).map(b => b.length), [200, 200, 1]);
  assert.deepEqual(arquivoBlocos(ids).flat(), ids);
  assert.deepEqual(arquivoBlocos([]), []);
});

test('recusa conhecida tem mensagem própria', () => {
  const t = [404, 409, 500].map(s => arquivoRecusa(s).t);
  assert.equal(new Set(t).size, 3);
  assert.ok([404, 409, 500].every(s => arquivoRecusa(s).s && arquivoRecusa(s).tipo));
});

test('totais de um grupo de cursos', () => {
  assert.deepEqual(arquivoTotais([{arquivos: [arq(1, 10), arq(2, null)]}, {arquivos: []}, {arquivos: [arq(3, 5)]}]), {cursos: 3, arquivos: 3, bytes: 15, semTamanho: 1});
});

test('conta o que o Canvas fechou', () => {
  assert.equal(arquivoFechados([{fechado: ['arquivos']}, {fechado: ['atividades', 'arquivos']}, {fechado: []}]), 'arquivos em 2 cursos, atividades em 1 curso');
  assert.equal(arquivoFechados([{fechado: []}]), '');
});

test('colunas de número e de data ordenam pelo valor, com ausente no começo', () => {
  const linhas = [{n: 8.5}, {n: 87.25}, {n: 87.5}, {n: null}, {n: 0}, {n: 8.25}];
  const col = arquivoNumero('n', 'N', 90, linhas, l => l.n, n => n == null ? 'Sem' : n.toLocaleString('pt-BR'));
  assert.deepEqual(Tabela.aplicar([col], linhas, {filtros: {}, ordem: {col: 'n', dir: 1}}).map(l => l.n), [null, 0, 8.25, 8.5, 87.25, 87.5]);
  assert.deepEqual(Tabela.opcoes([col], 'n', linhas, {filtros: {}}).map(o => o[0]), ['Sem', '0', '8,25', '8,5', '87,25', '87,5']);
  const datas = [{quando: '2025-02-10T10:00'}, {quando: null}, {quando: '2024-12-31T10:00'}], d = arquivoData('Prazo', 'Sem prazo');
  assert.deepEqual(Tabela.opcoes([d], 'quando', datas, {filtros: {}}).map(o => o[0]), ['Sem prazo', '31/12/2024', '10/02/2025']);
});

/* servidor falso: aceita um pedido por vez e termina depois de `voltas` consultas, como o de verdade */
function servidor(t, { voltas = 2, recusar = {}, falhas = [], erro = '', cair = false, tropecos = 0 } = {}){
  const r = {blocos: [], esperas: [], progresso: [], redesenhos: 0}, guardados = {};
  let faltam = 0, atual = [];
  t.mock.method(globalThis, 'setTimeout', (f, ms) => { r.esperas.push(ms); setImmediate(f); });
  const json = corpo => ({ok: true, status: 200, json: async () => corpo});
  Object.assign(globalThis, {
    location: {hash: '#arquivo'},
    desenhar: () => { r.redesenhos++; if (ARQUIVO_ESTADO.baixando) r.progresso.push(ARQUIVO_ESTADO.baixando.feitos); },
    enviar: async (rota, corpo) => {
      assert.equal(rota, '/api/baixar');
      const status = recusar[r.blocos.length] ?? (faltam ? 409 : 202);
      if (status !== 202) return {ok: false, status};
      r.blocos.push(corpo.ids.length); atual = corpo.ids; faltam = voltas;
      return {ok: true, status};
    },
    fetch: async rota => {
      if (rota === '/api/arquivos') return json({...guardados});
      if (tropecos-- > 0) throw new Error('uma falha só');
      if (cair) throw new Error('fora do ar');
      if (faltam && --faltam) return json({rodando: true, baixar: {feitos: 100, falhas: []}});
      for (const i of atual) guardados[i] = {nome: 'x', tamanho: 1};
      return json({rodando: false, erro, baixar: {feitos: atual.length, falhas}});
    }
  });
  Object.assign(ARQUIVO_ESTADO, {baixados: null, baixando: null, aviso: null});
  return r;
}
const muitos = n => Array.from({length: n}, (_, i) => i + 1);

test('só pede o próximo bloco depois que o anterior terminou', async t => {
  const r = servidor(t, {voltas: 3});
  await arquivoBaixar(muitos(450));
  assert.deepEqual(r.blocos, [200, 200, 50]);                 /* se não esperasse, o servidor daria 409 no segundo */
  assert.equal(r.esperas.length, 9);
  assert.ok(r.esperas.every(ms => ms >= 500), 'não martela o servidor');
  assert.deepEqual(r.progresso, [100, 300, 500]);             /* soma os blocos prontos; só redesenha quando muda */
  assert.deepEqual([ARQUIVO_ESTADO.baixando, ARQUIVO_ESTADO.aviso.tipo, ARQUIVO_ESTADO.aviso.t], [null, 'ok', '450 arquivos guardados.']);
  assert.equal(Object.keys(ARQUIVO_ESTADO.baixados).length, 450);
});

test('recusa no meio para e diz quantos já foram', async t => {
  const r = servidor(t, {recusar: {1: 409}});
  await arquivoBaixar(muitos(450));
  assert.deepEqual(r.blocos, [200]);
  assert.match(ARQUIVO_ESTADO.aviso.t, /ocupado/);
  assert.match(ARQUIVO_ESTADO.aviso.s, /200 de 450/);
  assert.equal(ARQUIVO_ESTADO.baixando, null);
});

test('erro da tarefa interrompe os blocos seguintes', async t => {
  const r = servidor(t, {erro: 'O Canvas pediu login'});
  await arquivoBaixar(muitos(201));
  assert.deepEqual([r.blocos, ARQUIVO_ESTADO.aviso.tipo, ARQUIVO_ESTADO.aviso.s], [[200], 'erro', 'O Canvas pediu login']);
});

test('falhas de cada bloco são somadas', async t => {
  servidor(t, {falhas: [{id: 7, nome: 'a.pdf', mensagem: 'bloqueado'}]});
  await arquivoBaixar(muitos(201));
  assert.match(ARQUIVO_ESTADO.aviso.t, /^2 arquivos não foram/);
  assert.match(ARQUIVO_ESTADO.aviso.s, /a\.pdf: bloqueado/);
});

test('app fora do ar durante a espera libera os botões', async t => {
  servidor(t, {cair: true});
  await arquivoBaixar([1]);
  assert.deepEqual([ARQUIVO_ESTADO.baixando, ARQUIVO_ESTADO.aviso.tipo], [null, 'erro']);
});

test('segundo clique não abre outro download, e outra tela não é redesenhada', async t => {
  const r = servidor(t);
  location.hash = '#hoje';
  await Promise.all([arquivoBaixar([1]), arquivoBaixar([2])]);
  assert.deepEqual([r.blocos, r.redesenhos], [[1], 0]);
});

test('uma consulta que falha não interrompe os blocos', async t => {
  const r = servidor(t, {tropecos: 2});
  await arquivoBaixar(muitos(250));
  assert.deepEqual([r.blocos, ARQUIVO_ESTADO.aviso.tipo], [[200, 50], 'ok']);
});

test('app fechado: diz isso e não esquece o que já estava guardado', async t => {
  servidor(t, {recusar: {0: 0}});
  ARQUIVO_ESTADO.baixados = {7: {nome: 'x', tamanho: 1}};
  globalThis.fetch = async () => { throw new Error('fora do ar'); };
  await arquivoBaixar([1]);
  assert.match(ARQUIVO_ESTADO.aviso.t, /fechado/);
  assert.deepEqual(Object.keys(ARQUIVO_ESTADO.baixados), ['7']);
});
