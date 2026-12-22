const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { filtrarAvisos, contarAvisos, avisosQuando, avisosComLinks } = require('../web/telas/avisos.js');

const itens = [
  { id: 'aviso-1', tipo: 'aviso', titulo: 'Avaliação remarcada', de: 'Professora Amostra', curso: 'Cálculo Inventado', naoLido: true, texto: 'Sala 201', partes: [] },
  { id: 'mensagem-2', tipo: 'mensagem', titulo: '(sem assunto)', de: 'Ana, Bia e mais 2', pessoas: ['Ana', 'Bia', 'Joãozinho Modelo', 'Zé'], curso: null, naoLido: false, texto: 'Até lá', partes: [{ autor: 'Ana', texto: 'Vamos à biblioteca?' }, { autor: null, texto: 'Até lá' }] },
  { id: 'forum-3', tipo: 'forum', titulo: 'Dúvidas', de: null, curso: 'Redes', naoLido: true, texto: '', partes: [{ autor: 'Beltrano', texto: 'Quando é a avaliação?' }] },
];
const ids = f => filtrarAvisos(itens, f).map(i => i.id);

test('pesquisa sem acento em título, texto, pessoa, curso e respostas', () => {
  assert.deepEqual(ids({ busca: 'AVALIACAO' }), ['aviso-1', 'forum-3']);
  assert.deepEqual(ids({ busca: 'joaozinho' }), ['mensagem-2']);
  assert.deepEqual(ids({ busca: 'biblioteca' }), ['mensagem-2']);
  assert.deepEqual(ids({ busca: 'calculo' }), ['aviso-1']);
  assert.deepEqual(ids({ busca: '  sala   amostra ' }), ['aviso-1'], 'todas as palavras, em qualquer campo');
  assert.deepEqual(ids({ busca: 'null' }), [], 'campo ausente não vira texto');
  assert.deepEqual(ids({ busca: '   ' }).length, 3);
});

test('tipo e não lidos se somam à pesquisa', () => {
  assert.deepEqual(ids({}), ['aviso-1', 'mensagem-2', 'forum-3']);
  assert.deepEqual(ids({ tipo: 'forum' }), ['forum-3']);
  assert.deepEqual(ids({ naoLidos: true }), ['aviso-1', 'forum-3']);
  assert.deepEqual(ids({ tipo: 'mensagem', naoLidos: true }), []);
});

test('a contagem de cada tipo respeita os outros filtros', () => {
  assert.deepEqual(contarAvisos(itens, { tipo: 'forum' }), { tudo: 3, aviso: 1, mensagem: 1, forum: 1 });
  assert.deepEqual(contarAvisos(itens, { tipo: 'mensagem', busca: 'avaliacao', naoLidos: true }), { tudo: 2, aviso: 1, mensagem: 0, forum: 1 });
});

test('data curta na lista', () => {
  const agora = new Date(2026, 11, 21, 20, 0);
  assert.deepEqual(['2026-12-21T08:05', '2026-12-20T23:59', '2026-03-02T10:00', '2025-12-21T10:00', null].map(d => avisosQuando(d, agora)),
    ['08:05', 'ontem', '02/03', '21/12/2025', 'sem data']);
});

/* as mesmas peças de app.js que o navegador usa */
const fonte = fs.readFileSync(path.join(__dirname, '../web/app.js'), 'utf8').split('\n');
const pecas = ['esc', 'bloco', 'vazio', 'paginaSegura', 'linkFora'].map(n => fonte.find(l => l.startsWith(`const ${n} = `)));
const pagina = { ic: () => '', telas: [] };
vm.createContext(pagina);
const ler = a => fs.readFileSync(path.join(__dirname, '../web', a), 'utf8');
vm.runInContext(`${ler('tabela.js')};${ler('modulos.js')};${pecas.join('\n')};${ler('telas/avisos.js')};telas.push(...TELAS);Object.assign(globalThis, {esc, linkFora});`, pagina);
const tela = pagina.telas[0];

test('links do texto só com http, com o resto escapado', () => {
  globalThis.esc = pagina.esc; globalThis.linkFora = pagina.linkFora;
  const r = avisosComLinks('veja https://exemplo.br/a?x=1&y=2). <b>javascript:alert(1)</b>');
  assert.match(r, /<a href="https:\/\/exemplo\.br\/a\?x=1&amp;y=2" [^>]*>https:\/\/exemplo\.br\/a\?x=1&amp;y=2<\/a>\)\. &lt;b&gt;javascript:/);
  assert.equal(r.match(/<a /g).length, 1);
});

test('conteúdo de fora nunca vira marcação da tela', () => {
  const mal = '<img src=x onerror="alert(1)"><script>alert(2)</script>', ruim = 'javascript:alert(3)';
  const base = { curso: mal, de: mal, titulo: mal, texto: mal, quando: '2026-12-01T10:00', naoLido: true, respostas: 1, url: ruim, anexos: [{ nome: mal, url: ruim }],
    partes: [{ autor: mal, quando: null, nivel: 1, texto: mal, anexos: [{ nome: mal, url: ruim }] }] };
  const lista = [{ ...base, id: 'aviso-1', tipo: 'aviso', html: mal }, { ...base, id: 'mensagem-2', tipo: 'mensagem', pessoas: [mal] }, { ...base, id: 'forum-"3', tipo: 'forum', html: mal }];
  const dados = { itens: lista, conversas: { total: 1, lidas: 1 }, respostas: { total: 1, lidas: 1 }, fechados: { avisos: 1, foruns: 1, mensagens: 1, respostas: 1 }, pendentes: 0 };
  for (const i of lista) {
    const [acoes, corpo] = tela.desenhar(dados, { ...tela.estado, aberto: i.id, busca: mal });
    for (const h of [acoes, corpo]) assert.doesNotMatch(h, /<script|<img|href="javascript|"3"/i);
    assert.equal((corpo.match(/<iframe/g) || []).length, i.tipo === 'mensagem' ? 0 : 1);
  }
});

test('diz quando a lista foi cortada e que nada é marcado como lido', () => {
  const dados = { itens: Array.from({ length: 95 }, (_, n) => ({ ...itens[1], id: `mensagem-${n}`, quando: null, anexos: [], respostas: 0 })),
    conversas: { total: 220, lidas: 60 }, respostas: { total: 0, lidas: 0 }, fechados: { avisos: 0, foruns: 0, mensagens: 0, respostas: 0 }, pendentes: 0 };
  const estado = { ...tela.estado }, linhas = () => tela.desenhar(dados, estado)[1].match(/data-acao="abrir"/g).length;
  const corpo = tela.desenhar(dados, estado)[1];
  assert.match(corpo, /não marca como lido no Canvas/);
  assert.match(corpo, /60 mais recentes de 220/);
  assert.equal(linhas(), 40);
  tela.acoes.mais(null, estado); assert.equal(linhas(), 80);
  tela.acoes.tipo({ dataset: { tipo: 'mensagem' } }, estado); assert.equal(linhas(), 40, 'trocar o filtro volta ao começo');
});

test('diz o que não entra na cópia, só no tipo a que se refere', () => {
  const dados = { itens: [{ ...itens[2], partes: [], quando: null, html: '', anexos: [], respostas: 4, pendente: true }], conversas: { total: 3, lidas: 3 }, respostas: { total: 1, lidas: 1 },
    fechados: { avisos: 0, foruns: 0, mensagens: 0, respostas: 0 }, pendentes: 1 };
  const corpo = (tipo, aberto = null) => tela.desenhar(dados, { ...tela.estado, tipo, aberto })[1];
  assert.match(corpo('aviso'), /último ano/); assert.doesNotMatch(corpo('aviso'), /arquivadas/);
  assert.match(corpo('mensagem'), /arquivadas/); assert.doesNotMatch(corpo('mensagem'), /último ano/);
  assert.match(corpo('tudo'), /arquivadas/); assert.match(corpo('tudo'), /último ano/);
  assert.match(corpo('forum'), /Respostas de 1 item ainda não estavam prontas/);
  assert.match(corpo('forum', 'forum-3'), /ainda não tinha preparado as respostas/);
});
