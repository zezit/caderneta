const test = require('node:test');
const assert = require('node:assert');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const Busca = require('../web/busca.js');

const item = (titulo, resto = {}) => ({ titulo, detalhe: '', texto: '', item: titulo, ...resto });
const achar = (itens, texto) => Busca.procurar([Busca.preparar('x', itens)], texto);
const titulos = (itens, texto) => achar(itens, texto).itens.map(i => i.titulo);

test('sem acento, sem caixa e com todas as palavras, em qualquer campo', () => {
  const l = [item('Avaliação', { detalhe: 'Cálculo', texto: 'na sala 201' }), item('Aviso', { texto: 'avaliacao' })];
  assert.deepEqual(titulos(l, 'AVALIACAO'), ['Avaliação', 'Aviso']);
  assert.deepEqual(titulos(l, '  sala   calculo avalia '), ['Avaliação']);
  assert.deepEqual(titulos(l, 'sala 999'), []);
});

test('campo vazio não traz nada e campo ausente não vira texto', () => {
  assert.deepEqual(achar([item('A')], '   '), { itens: [], total: 0 });
  assert.deepEqual(titulos([item('A', { detalhe: null, texto: undefined })], 'null'), []);
  assert.deepEqual(titulos([item('A', { detalhe: null, texto: undefined })], 'undefined'), []);
});

test('ordem: título começa, título contém, resto; depois o mais recente; sem data no fim', () => {
  const l = [item('Outra', { texto: 'prova' }), item('A prova', { quando: '2026-01-01' }), item('Prova velha', { quando: '2026-01-01' }), item('Prova sem data'),
    item('Prova nova', { quando: '2026-05-01T10:00' }), item('Sua prova', { quando: '2026-03-01' })];
  assert.deepEqual(titulos(l, 'prova'), ['Prova nova', 'Prova velha', 'Prova sem data', 'Sua prova', 'A prova', 'Outra']);
  assert.deepEqual(titulos([item('Final da prova'), item('Prova final')], 'prova final'), ['Prova final', 'Final da prova'], 'começa com tudo o que foi digitado');
});

test('empate fica na ordem das telas e da lista', () => {
  const g = [Busca.preparar('a', [item('T1'), item('T2')]), Busca.preparar('b', [item('T3')])];
  assert.deepEqual(Busca.procurar(g, 't').itens.map(i => [i.tela, i.titulo]), [['a', 'T1'], ['a', 'T2'], ['b', 'T3']]);
});

test('no máximo 50, com o total', () => {
  const r = achar(Array.from({ length: 132 }, (_, i) => item(`Item ${i}`)), 'item');
  assert.deepEqual([r.itens.length, r.total], [50, 132]);
});

test('trecho mostra onde a palavra está no texto', () => {
  const longo = `${'começo '.repeat(30)}a Avaliação será na sala 201 ${'fim '.repeat(60)}`;
  const t = Busca.trecho(longo, 'avaliacao');
  assert.ok(t.startsWith('…') && t.endsWith('…') && t.includes('Avaliação') && t.length <= 162, t);
  assert.equal(Busca.trecho('uma linha\n\ncurta', 'curta'), 'uma linha curta');
  assert.equal(Busca.trecho('texto', 'nada'), '');
});

test('2000 itens e 1,5 MB: prepara uma vez e responde rápido', () => {
  const frase = 'A avaliação de cálculo será na próxima semana, às 19h, em São Gabriel. ', itens = Array.from({ length: 2000 }, (_, i) => item(`Título número ${i}`, { texto: frase.repeat(11), quando: '2026-01-01' }));
  let t = performance.now(); const g = [Busca.preparar('x', itens)]; const preparo = performance.now() - t;
  t = performance.now(); for (const p of ['a', 'avaliacao', 'sao gabriel 19h', 'numero 1999', 'nadaaqui']) Busca.procurar(g, p); const cinco = performance.now() - t;
  assert.ok(preparo < 1000 && cinco < 500, `preparo ${preparo} ms, cinco buscas ${cinco} ms`);
});

/* ---------- o que cada tela declara ---------- */
/* todas no mesmo escopo, como no navegador */
const web = path.join(__dirname, '..', 'web'), ler = f => fs.readFileSync(path.join(web, f), 'utf8');
const nomes = fs.readdirSync(path.join(web, 'telas')).filter(f => f.endsWith('.js')).sort();
const telas = vm.runInNewContext([ler('tabela.js'), ler('modulos.js'), 'const TAB = {}, CSS = {escape: s => s}, matchMedia = () => ({matches:false}), requestAnimationFrame = f => {};', ...nomes.map(f => ler(`telas/${f}`)),
  '({TELAS, TAB})'].join('\n'), { console, Intl, localStorage: { getItem: () => null }, setTimeout });
const T = id => telas.TELAS.find(t => t.id === id), plano = x => JSON.parse(JSON.stringify(x));
/* abre cada resultado e devolve o estado e o seletor */
const abrir = (id, dados, i) => { const t = T(id), estado = JSON.parse(t.inicial), alvo = t.abrirItem(plano(i), estado, dados); return [plano(estado), alvo]; };

const DADOS = {
  arquivo: { cursos: [{ id: 5, nome: 'Cálculo', semestre: '2023/1', media: 80, fechado: [], atividades: [{ id: 1, nome: 'Lista 1', quando: null }], arquivos: [{ id: 2, nome: 'limites.pdf', quando: '2023-03-01T10:00' }],
    entregues: [{ id: 3, nome: 'resposta.pdf', atividade: 'Lista 1', quando: null }], modulos: [{ nome: 'Unidade 1', itens: ['Vídeo'] }] }] },
  avisos: { itens: Array.from({ length: 60 }, (_, n) => ({ id: `aviso-${n}`, tipo: 'aviso', titulo: `Aviso ${n}`, de: 'Ana', curso: null, quando: null, texto: 'oi', partes: [], anexos: [] }))
    .concat({ id: 'mensagem-1', tipo: 'mensagem', titulo: 'Assunto', de: null, pessoas: ['Bia'], curso: 'C', quando: '2026-12-01T10:00', texto: 'fim', partes: [{ autor: 'Bia', texto: 'meio', anexos: [{ nome: 'x.pdf' }] }], anexos: [] }) },
  hoje: { itens: [{ id: 'assignment-1', tipo: 'tarefa', titulo: 'Lista "1"', curso: 'C', semestre: '2026/2', quando: '2020-01-01T10:00', situacao: 'entregue', exige: true, entregue_em: null, url: 'https://x.example/a"b' },
    { id: 'calendar_event-2', tipo: 'evento', titulo: 'Aula', curso: null, semestre: '', quando: '2020-01-01T10:00', situacao: 'sem_entrega', url: '' }] },
  provas: { eventos: [['prova', 'Prova'], ['entrega', 'Lista'], ['teste', 'Teste', 'pendente'], ['teste', 'Treino', null], ['evento', 'Aula']].map(([tipo, titulo, situacao], n) =>
    ({ id: `e-${n}`, tipo, titulo, situacao, curso: 'C', inicio: '2026-12-20T10:00', fim: null, local: null, url: 'https://x.example/1' })) },
  notas: { cursos: [{ id: 9, nome: 'Redes', semestre: '2026/2', professores: ['Ana'], atividades: [{ id: 1, nome: 'Lista', quando: null, nota: 8.5, valor: 10, conceito: null, situacao: 'avaliada', comentarios: [{ texto: 'Bom trabalho' }] }] }] },
  materiais: { cursos: [{ id: 7, nome: 'C', semestre: '2026/2', modulos: [{ nome: 'Unidade 1', itens: [{ tipo: 'arquivo', titulo: 'Apostila', alvo: 1 }, { tipo: 'link', titulo: 'Vídeo', alvo: 'https://x.example' }, { tipo: 'titulo', titulo: 'Leituras', alvo: null }, { tipo: 'pagina', titulo: 'P', alvo: 'p' }] }],
    paginas: [{ id: 'p', titulo: 'P', texto: 'limites e derivadas', quando: '2026-01-01T10:00' }], arquivos: [{ id: 1, nome: 'cap1.pdf', tipo: 'PDF', pasta: 'Aulas', quando: null }] }] },
};
const de = id => plano(T(id).buscar(DADOS[id]));

test('toda tela com dados próprios pode ser pesquisada e aberta', () => {
  for (const t of telas.TELAS.filter(t => t.id !== 'novidades' && DADOS[t.id])) {
    const l = t.buscar(DADOS[t.id]);
    assert.ok(l.length, t.id);
    for (const i of l) { assert.ok(i.titulo && i.item != null, t.id); abrir(t.id, DADOS[t.id], i.item); }
    assert.equal(t.abrirItem('não existe mais', JSON.parse(t.inicial), DADOS[t.id]), undefined, `${t.id}: item que sumiu só abre a tela`);
  }
});

test('avisos: acha no meio da conversa e nos anexos, e abre mesmo com filtro e lista cortada', () => {
  const m = de('avisos').find(i => i.item === 'mensagem-1');
  for (const p of ['bia', 'meio', 'x.pdf']) assert.deepEqual(titulos([m], p), ['Assunto'], p);
  const [estado, alvo] = abrir('avisos', DADOS.avisos, 'mensagem-1');
  assert.deepEqual([estado.aberto, estado.tipo, estado.busca, estado.limite >= 61, alvo], ['mensagem-1', 'tudo', '', true, '#avisos-mensagem-1']);
});

test('hoje: evento fica com Provas, e o grupo fechado abre', () => {
  assert.deepEqual(de('hoje').map(i => i.titulo), ['Lista "1"']);
  const [estado, alvo] = abrir('hoje', DADOS.hoje, 'assignment-1');
  assert.deepEqual([estado, alvo], [{ abertos: { entregues: true }, todas: true }, '.hoje-item[data-id="assignment-1"] :is(a, b:not(:has(a)))']);
});

test('provas: só o que não está em Hoje, no mês e no dia certos', () => {
  assert.deepEqual(de('provas').map(i => i.titulo), ['Prova', 'Treino', 'Aula']);
  const [estado] = abrir('provas', DADOS.provas, 'e-0');
  assert.deepEqual([estado.mes, estado.dia], ['2026-12', '2026-12-20']);
});

test('notas: a matéria e cada atividade, com os comentários', () => {
  const l = de('notas');
  assert.deepEqual(l.map(i => [i.titulo, i.item]), [['Redes', [9]], ['Lista', [9, 1]]]);
  assert.deepEqual(titulos(l, 'bom trabalho'), ['Lista']);
  telas.TAB['notas-9'] = { filtros: { nome: { texto: 'z' } } };
  assert.deepEqual(abrir('notas', DADOS.notas, [9, 1]), [{ curso: '9', linha: '1' }, '#notas-a-1']);
  assert.equal(telas.TAB['notas-9'], undefined, 'um filtro antigo esconderia a linha');
});

test('notas: a novidade de faltas, do SGA, abre a matéria do Canvas', () => {
  const estado = {}, sga = { disciplinas: [{ nome: 'REDES', turma: '1.1', ano: 2026, semestre: 2 }] };
  T('notas').abrirItem('1.1 REDES', estado, DADOS.notas, sga);
  assert.equal(estado.curso, '9');
  T('notas').abrirItem('1.1 REDES', estado, null, sga);
  assert.equal(estado.curso, 'sga-1.1', 'sem o Canvas, abre só as faltas');
});

test('materiais: arquivo pelo nome ou pelo título no módulo, página pelo texto, link e módulo', () => {
  const l = de('materiais');
  assert.deepEqual(titulos(l, 'apostila'), ['cap1.pdf']);
  assert.deepEqual(titulos(l, 'derivadas'), ['P']);
  assert.deepEqual(l.map(i => i.titulo).sort(), ['P', 'Unidade 1', 'Vídeo', 'cap1.pdf']);
  const estado = q => { const e = abrir('materiais', DADOS.materiais, l.find(i => i.titulo === q).item)[0]; return [e.curso, e.aba, e.pagina, e.busca]; };
  assert.deepEqual([estado('cap1.pdf'), estado('P'), estado('Vídeo')], [[7, 'arquivos', null, 'cap1.pdf'], [7, 'paginas', 'p', ''], [7, 'modulos', null, 'Vídeo']]);
});
