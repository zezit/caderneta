const test = require('node:test');
const assert = require('node:assert');
const Materiais = require('../web/telas/materiais.js');

const arq = (id, tamanho, mais) => ({id, nome: `a${id}.pdf`, tamanho, bloqueado: false, ...mais});

test('tamanho legível e ausente', () => {
  assert.deepEqual([0, 900, 18022, 2411724, 734003200, 3 * 1024 ** 3, null].map(Materiais.tamanho), ['0 B', '900 B', '18 KB', '2,3 MB', '700 MB', '3 GB', 'Não informado']);
  assert.deepEqual([10, 1024 ** 2, 20 * 1024 ** 2, 300 * 1024 ** 2, null].map(Materiais.faixa), ['Até 1 MB', 'Até 1 MB', '10 a 100 MB', 'Mais de 100 MB', 'Não informado']);
});

test('baixar todos: só o que falta e o que dá, até 200 por vez', () => {
  const lista = [arq(1, 10), arq(2, 20), arq(3, 30, {bloqueado: true}), arq(4, 600 * 1024 ** 2), arq(5, null), arq(6, 60)];
  assert.deepEqual(Materiais.aBaixar(lista, {1: {tamanho: 10}, 6: {tamanho: 59}}), {ids: [2, 6], total: 80, resto: 0});
  const muitos = Materiais.aBaixar(Array.from({length: 250}, (_, i) => arq(i + 1, 1)), {});
  assert.deepEqual([muitos.ids.length, muitos.total, muitos.resto], [200, 200, 50]);
});

test('situação de cada arquivo', () => {
  assert.deepEqual([[arq(1, 10), {}], [arq(1, 10), {1: {tamanho: 10}}], [arq(1, 10), {1: {tamanho: 9}}], [arq(1, null, {bloqueado: true}), {}], [arq(1, 600 * 1024 ** 2), {}], [arq(1, null), {}]]
    .map(([a, b]) => Materiais.situacao(a, b)), ['falta', 'pronto', 'mudou', 'bloqueado', 'grande', 'falta']);
});

test('pesquisa sem acento em cada aba, com o trecho achado', () => {
  const norm = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const curso = {modulos: [{nome: 'Unidade 1', itens: [{titulo: 'Equações'}, {titulo: 'Vídeo'}]}, {nome: 'Equação final', itens: [{titulo: 'x'}]}],
    paginas: [{titulo: 'Início', texto: 'a'.repeat(200) + ' veja as equações do capítulo'}, {titulo: 'Outra', texto: ''}], arquivos: [arq(1, 1, {nome: 'equacoes.pdf'}), arq(2, 1)]};
  const r = Materiais.procurar(curso, 'EQUAC', norm);
  assert.deepEqual(r.modulos.map(m => m.itens.length), [1, 1]);
  assert.equal(r.itens, 2);
  assert.deepEqual([r.paginas.length, r.arquivos.length], [1, 1]);
  assert.match(Materiais.trecho(curso.paginas[0].texto, 'equac', norm), /^….*veja as equações/);
  assert.equal(Materiais.trecho('curto', '', norm), 'curto');
  assert.equal(Materiais.procurar(curso, ' ', norm).itens, 3);
});

test('sem escolha, abre a primeira aba com algo; a escolhida vale mesmo vazia', () => {
  const abas = [['modulos', 'Módulos', 0], ['paginas', 'Páginas', 0], ['arquivos', 'Arquivos', 3]];
  assert.equal(Materiais.abaAberta(abas, null), 'arquivos');
  assert.equal(Materiais.abaAberta(abas, 'paginas'), 'paginas');
  assert.equal(Materiais.abaAberta(abas.map(a => [a[0], a[1], 0]), null), 'modulos');
});

/* ---------- a tela, com as peças de app.js no lugar: tabela() filtra e desenha tudo o que recebe ---------- */
const Tabela = require('../web/tabela.js');
const vm = require('node:vm');
const app = require('node:fs').readFileSync(require('node:path').join(__dirname, '../web/app.js'), 'utf8');
const trechoDe = (de, ate) => app.slice(app.indexOf(de), app.indexOf(ate, app.indexOf(de)));
const { dataBR } = require('../web/modulos.js');
function cenario(status = {rodando:false}, baixados = {}){
  Object.assign(globalThis, {Tabela, TAB:{}, MENUS:{}, menu:null, STATUS:status, ARQUIVOS:baixados, dataBR, ic: () => '', linkFora: (u, t) => t, paginaSegura: h => h,
    esc: s => String(s), vazio: (t, s) => `<p>${t}${s}</p>`, bloco: v => `<p>${v.t} ${v.s}</p>`});
  vm.runInThisContext(`globalThis.tabela = ${trechoDe('function tabela(', '\n/* ---------- grades alternativas')}`);
}
const estado = mais => ({curso:null, aba:'arquivos', busca:'', pagina:null, pediu:false, recusa:'', mostrar:200, ...mais});
const cursoCom = mais => ({id:1, nome:'C', semestre:'', modulos:[], paginas:[], arquivos:[], fechado:[], sem_acesso:0, ...mais});
const muitos = n => Array.from({length:n}, (_, i) => arq(i + 1, i + 1, {nome:`f${String(i + 1).padStart(4, '0')}.pdf`, tipo: i < 1500 ? 'PDF' : 'Word', pasta:'', quando:null}));
const linhas = html => (html.match(/<tr class/g) ?? []).length;
const html = (curso, e) => Materiais.desenhar({cursos:[curso]}, e)[1];

test('muitos arquivos aparecem em partes, mas filtro, ordem e menu valem para todos', () => {
  cenario();
  const curso = cursoCom({arquivos:muitos(2000)}), e = estado();
  let h = html(curso, e);
  assert.equal(linhas(h), 200);
  assert.match(h, /200 de 2\.000 arquivos/);
  Materiais.acoes.mais(null, e);
  assert.equal(linhas(html(curso, e)), 400);
  TAB['materiais-1'] = {filtros:{tipo:{marcados:['Word'], texto:''}}, ordem:{col:'nome', dir:-1}};
  h = html(curso, estado());
  assert.match(h, /200 de 500 arquivos/);
  assert.ok(h.indexOf('f2000.pdf') > 0 && h.indexOf('f2000.pdf') < h.indexOf('f1999.pdf') && !h.includes('f1501.pdf'));
  assert.match(MENUS['materiais-1:tipo'](), /PDF<\/span><small>1500<.*Word<\/span><small>500</s);
  assert.equal(linhas(html(curso, estado({busca:'f0007'}))), 0, 'pesquisa e filtro da coluna valem juntos');
  assert.doesNotMatch(html(cursoCom({arquivos:muitos(200)}), estado()), /Mostrar mais/);
});

test('muitos itens de módulo aparecem em partes', () => {
  cenario();
  const item = i => ({tipo:'tarefa', titulo:`item ${i};`, alvo:null, bloqueado:false});
  const modulos = [{nome:'A', itens:Array.from({length:150}, (_, i) => item(i))}, {nome:'Vazio', itens:[]}, {nome:'B', itens:Array.from({length:850}, (_, i) => item(i + 150))}];
  const curso = cursoCom({modulos}), h = html(curso, estado({aba:'modulos'}));
  assert.ok(h.includes('item 0;') && h.includes('Vazio') && h.includes('item 170;') && !h.includes('item 210;'));
  assert.match(h, /de 1\.000 itens/);
  assert.ok(html(curso, estado({aba:'modulos', mostrar:1200})).includes('item 999;'));
  assert.ok(html(curso, estado({aba:'modulos', busca:'item 999;'})).includes('item 999;'));
});

test('trocar de curso, de aba ou de pesquisa volta para a primeira parte', () => {
  for (const [acao, valor] of [['curso', {dataset:{id:'1'}}], ['aba', {dataset:{id:'arquivos'}}], ['buscar', {value:'x'}]]) {
    const e = estado({mostrar:800});
    Materiais.acoes[acao](valor, e);
    assert.equal(e.mostrar, 200, acao);
  }
});

test('o foco tem para onde ir: mesmo id antes, durante e depois de baixar, sem repetir id', () => {
  const curso = cursoCom({arquivos:[arq(1, 10, {tipo:'PDF', pasta:'', quando:null})], modulos:[{nome:'M', itens:[1, 2].map(n => ({tipo:'arquivo', titulo:`t${n}`, alvo:1, bloqueado:false}))}]});
  for (const aba of ['arquivos', 'modulos']) {
    const ids = [[{rodando:false}, {}], [{rodando:true, tarefa:'baixar'}, {}], [{rodando:false}, {1:{tamanho:10}}]].map(([s, b]) => {
      cenario(s, b);
      const h = html(curso, estado({aba})), l = [...h.matchAll(/ id="(mat-(?:b|todos)[^"]*)"/g)].map(m => m[1]);
      assert.equal(new Set(l).size, l.length);
      assert.doesNotMatch(h, / disabled/);
      assert.equal(/aria-disabled="true"/.test(h), s.rodando);
      return l.sort();
    });
    assert.deepEqual(ids[1], ids[0]);
    assert.deepEqual(ids[2], ids[0]);
  }
});

test('botão desligado não pede nada', () => {
  let pedidos = 0;
  globalThis.iniciar = () => { pedidos++; return Promise.resolve(202); };
  const dados = {cursos:[cursoCom({arquivos:[arq(1, 10)]})]}, clicar = () => { Materiais.acoes.baixar({dataset:{id:'1'}}, estado()); Materiais.acoes.todos({dataset:{}}, estado(), dados); };
  cenario({rodando:true, tarefa:'sync'}); clicar();
  assert.equal(pedidos, 0);
  cenario(); clicar();
  assert.equal(pedidos, 2);
});

test('arquivo trocado com o mesmo tamanho aparece como mudado', () => {
  const b = {1: {tamanho:10, quando:'2026-08-01T10:00'}};
  assert.deepEqual(['2026-08-01T10:00', '2026-08-01T10:01', '2026-07-01T10:00', null].map(quando => Materiais.situacao(arq(1, 10, {quando}), b)), ['pronto', 'mudou', 'pronto', 'pronto']);
});

test('a nota das páginas sem texto conta que o limite é dividido entre os cursos', () => {
  cenario();
  const h = html(cursoCom({paginas:[{id:'a', titulo:'A', texto:'', html:null, falta:'limite', quando:null}]}), estado());
  assert.match(h, /300 páginas por atualização, divididas entre os cursos/);
});
