/* Busca geral. Em cima, a conta, sem tela: usada pelo navegador e pelos testes. Embaixo, a janela que ela usa. */
if (typeof Tabela === 'undefined') globalThis.Tabela = require('./tabela.js');
const Busca = (() => {
  const MAXIMO = 50, TRECHO = 160;
  const palavrasDe = texto => Tabela.norm(texto).split(/\s+/).filter(Boolean);
  /* itens de uma tela -> os mesmos, com o texto já sem acento. É a parte cara: uma vez por carga. */
  const preparar = (tela, itens) => itens.map(i => {
    const t = Tabela.norm(i.titulo);
    return {...i, tela, t, tudo: `${t}\n${Tabela.norm(i.detalhe ?? '')}\n${Tabela.norm(i.texto ?? '')}`};
  });
  /* todas as palavras precisam aparecer. Ordem: título começa com o que foi digitado, título tem todas as palavras, resto;
     depois a data mais nova, sem data no fim; empate fica na ordem das telas e da lista. */
  function procurar(grupos, texto, maximo = MAXIMO) {
    const palavras = palavrasDe(texto), frase = palavras.join(' '), niveis = [[], [], []];
    if (!palavras.length) return {itens: [], total: 0};
    for (const g of grupos) for (const i of g)
      if (palavras.every(p => i.tudo.includes(p))) niveis[i.t.startsWith(frase) ? 0 : palavras.every(p => i.t.includes(p)) ? 1 : 2].push(i);
    const data = i => i.quando ?? '';
    for (const n of niveis) n.sort((a, b) => data(a) < data(b) ? 1 : data(a) > data(b) ? -1 : 0);
    const todos = niveis.flat();
    return {itens: todos.slice(0, maximo), total: todos.length};
  }
  /* pedaço do texto em volta da primeira palavra achada nele */
  function trecho(texto, busca, guarda = {}) {                  /* guarda: o item, para preparar um texto longo uma vez só e não a cada tecla */
    const plano = guarda.plano ??= (texto ?? '').normalize('NFC').replace(/\s+/g, ' ').trim(), sem = guarda.sem ??= Tabela.norm(plano);
    const i = Math.min(...palavrasDe(busca).map(p => sem.indexOf(p)).filter(n => n >= 0));
    if (i === Infinity) return '';
    const de = i > 60 ? i - 40 : 0;
    return (de ? '…' : '') + plano.slice(de, de + TRECHO) + (plano.length > de + TRECHO ? '…' : '');
  }
  return {preparar, procurar, trecho, palavrasDe};
})();

/* ---------- janela: usa as peças de app.js ---------- */
const buscaIndice = {};                                         /* tela -> {dados, itens}: refeito só quando os dados mudam */
let buscaAtivo = null, buscaItens = [], buscaVolta = null;
/* telas na ordem do menu, cada uma com os dados que tem agora */
const buscaTelas = () => GRUPOS.flatMap(g => g[1]).map(id => { const t = TELAS.find(t => t.id === id); return t ? {id, t, modulo:MODULOS[t.modulo], dados:MODULOS[t.modulo]?.dados} : {id, t:BUSCA_FIXA[id], dados:D}; }).filter(x => x.t?.buscar);
function buscaIndexar({id, t, dados}){
  if (!dados) return null;
  if (buscaIndice[id]?.dados !== dados) {
    let itens = null;
    try { itens = Busca.preparar(id, t.buscar(dados)); } catch (e) { console.warn(`busca em ${id}:`, e); }      /* uma tela com problema não derruba as outras */
    buscaIndice[id] = {dados, itens};
  }
  return buscaIndice[id].itens;
}
function buscaLinha(i, n, texto){
  const visivel = Tabela.norm(`${i.titulo}\n${i.detalhe ?? ''}`), fora = Busca.palavrasDe(texto).filter(p => !visivel.includes(p));
  const pedaco = fora.length ? Busca.trecho(i.texto, fora.join(' '), i) : '';
  return `<li role="option" id="busca-r-${n}" data-n="${n}" aria-selected="${i === buscaAtivo}">${ic(i.tela)}<span><b>${esc(i.titulo)}</b>${i.detalhe ? `<span class="sub">${esc(i.detalhe)}</span>` : ''}${pedaco ? `<span class="sub busca-trecho">${esc(pedaco)}</span>` : ''}</span><span class="sub">${esc(NOMES[i.tela])}</span></li>`;
}
function buscaDesenhar(){
  const campo = document.getElementById('busca-campo'), lista = document.getElementById('busca-lista'), texto = campo.value;
  const telas = buscaTelas(), grupos = telas.map(buscaIndexar), {itens, total} = Busca.procurar(grupos.filter(Boolean), texto);
  const carregando = telas.some(x => x.modulo?.carregando), sem = telas.filter((x, n) => !grupos[n] && !x.modulo?.carregando).map(x => NOMES[x.id]);
  buscaItens = itens;
  if (!itens.includes(buscaAtivo)) buscaAtivo = itens[0] ?? null;
  lista.innerHTML = itens.map((i, n) => buscaLinha(i, n, texto)).join('');
  lista.hidden = !itens.length;
  document.getElementById('busca-nota').textContent = [
    !texto.trim() ? 'Procura em títulos e textos de todas as telas.' : !total ? (carregando ? '' : 'Nada encontrado.') : total > itens.length ? `Mostrando ${itens.length} de ${total}. Mais palavras diminuem a lista.` : `${total} ${total === 1 ? 'resultado' : 'resultados'}.`,
    carregando && 'Carregando…', sem.length && `Sem dados ainda: ${sem.join(', ')}.`].filter(Boolean).join(' ');
  buscaMarcar();
}
function buscaMarcar(){
  const n = buscaItens.indexOf(buscaAtivo);
  document.querySelectorAll('#busca-lista [role=option]').forEach((l, i) => l.setAttribute('aria-selected', i === n));
  const campo = document.getElementById('busca-campo');
  if (n < 0) campo.removeAttribute('aria-activedescendant'); else campo.setAttribute('aria-activedescendant', `busca-r-${n}`);
  campo.setAttribute('aria-expanded', n >= 0);
  document.getElementById(`busca-r-${n}`)?.scrollIntoView({block:'nearest'});
}
function abrirBusca(){
  const janela = document.getElementById('busca'), campo = document.getElementById('busca-campo');
  if (janela.open) { campo.select(); return; }
  if (menu) { menu = null; desenhar(); }
  buscaVolta = comoAchar(document.activeElement);
  campo.value = ''; buscaAtivo = null;
  janela.showModal(); campo.focus();
  for (const {t, modulo} of buscaTelas()) if (t.modulo && (!modulo?.falta || modulo.velho)) carregarModulo(t.modulo)?.then(() => { if (janela.open) buscaDesenhar(); });
  buscaDesenhar();
}
function buscaEscolher(i){
  if (!i) return;
  buscaVolta = null;                                            /* o foco vai para o item, não para onde estava */
  document.getElementById('busca').close();
  const fixa = BUSCA_FIXA[i.tela];
  if (fixa) irPara(i.tela, () => fixa.abrirItem(i.item)); else abrirNaTela(i.tela, i.item);
}
if (typeof document !== 'undefined') {
  const janela = document.getElementById('busca'), campo = document.getElementById('busca-campo');
  addEventListener('keydown', e => {
    const atalho = (e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === 'k';
    const barra = e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.closest?.('input:not([type=checkbox]), textarea, [contenteditable]');
    if (atalho || barra) { e.preventDefault(); abrirBusca(); }
  });
  addEventListener('click', e => { if (e.target.closest?.('#abrir-busca')) abrirBusca(); });
  campo.addEventListener('input', () => { buscaAtivo = null; buscaDesenhar(); });
  campo.addEventListener('keydown', e => {
    if (e.isComposing) return;
    const passo = {ArrowDown:1, ArrowUp:-1}[e.key], n = buscaItens.length;
    if (passo && n) { e.preventDefault(); buscaAtivo = buscaItens[(buscaItens.indexOf(buscaAtivo) + passo + n) % n]; buscaMarcar(); }
    if (e.key === 'Enter') { e.preventDefault(); buscaEscolher(buscaAtivo); }
  });
  janela.addEventListener('click', e => {
    if (e.target === janela) janela.close();
    else buscaEscolher(buscaItens[e.target.closest('[role=option]')?.dataset.n]);
  });
  /* o navegador devolve o foco; se a tela foi refeita nesse meio-tempo, o elemento de antes não existe mais */
  janela.addEventListener('close', () => { if (buscaVolta && document.activeElement === document.body) document.querySelector(buscaVolta)?.focus({preventScroll:true}); });
}
if (typeof module !== 'undefined') module.exports = Busca;
