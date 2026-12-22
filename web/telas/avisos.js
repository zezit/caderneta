/* Avisos, mensagens e fóruns em uma caixa de entrada só de leitura. */
if (typeof registrarTela === 'undefined') globalThis.registrarTela = () => {};
if (typeof Tabela === 'undefined') globalThis.Tabela = require('../tabela.js');

const AVISOS_TIPOS = { tudo: ['Tudo'], aviso: ['Avisos', 'Aviso'], mensagem: ['Mensagens', 'Mensagem'], forum: ['Fóruns', 'Fórum'] };
const AVISOS_PASSO = 40;
const avisosEstreita = () => matchMedia('(max-width:900px)').matches;

/* ---------- filtro ---------- */
const avisosBusca = new WeakMap();
function avisosTexto(i){
  if (!avisosBusca.has(i)) avisosBusca.set(i, Tabela.norm([i.titulo, i.texto, i.de, i.curso, ...(i.pessoas ?? []), ...i.partes.flatMap(p => [p.autor, p.texto])].filter(Boolean).join('\n')));
  return avisosBusca.get(i);
}
function filtrarAvisos(itens, { tipo = 'tudo', busca = '', naoLidos = false }){
  const palavras = Tabela.norm(busca).split(/\s+/).filter(Boolean);
  return itens.filter(i => (tipo === 'tudo' || i.tipo === tipo) && (!naoLidos || i.naoLido) && palavras.every(p => avisosTexto(i).includes(p)));
}
function contarAvisos(itens, filtro){
  const n = { tudo: 0, aviso: 0, mensagem: 0, forum: 0 };
  for (const i of filtrarAvisos(itens, { ...filtro, tipo: 'tudo' })) { n.tudo++; n[i.tipo]++; }
  return n;
}

/* ---------- peças ---------- */
function avisosQuando(iso, agora = new Date()){
  if (!iso) return 'sem data';
  const [dia, hora] = iso.split('T'), hoje = [agora.getFullYear(), agora.getMonth() + 1, agora.getDate()];
  const ontem = new Date(hoje[0], hoje[1] - 1, hoje[2] - 1), igual = (a, m, d) => dia === [a, String(m).padStart(2, '0'), String(d).padStart(2, '0')].join('-');
  if (igual(...hoje)) return hora;
  if (igual(ontem.getFullYear(), ontem.getMonth() + 1, ontem.getDate())) return 'ontem';
  const [a, m, d] = dia.split('-');
  return +a === hoje[0] ? `${d}/${m}` : `${d}/${m}/${a}`;
}
/* endereços escritos no texto viram links; pontuação do fim da frase fica de fora */
const avisosComLinks = t => t.split(/(https?:\/\/[^\s<>"']*[^\s<>"'.,;:!?)\]])/i).map((p, n) => n % 2 ? linkFora(p, p) : esc(p)).join('');
const avisosAnexos = l => !l.length ? '' : `<ul class="avisos-anexos">${l.map(a => `<li>${linkFora(a.url, a.nome)}</li>`).join('')}</ul>`;

const avisosQuem = i => [i.de ?? (i.tipo === 'mensagem' ? 'Só você' : 'Autor não informado'), i.curso].filter(Boolean).join(' · ');
/* a página isolada não diz a própria altura: texto curto ganha um quadro baixo, e o que passar rola dentro dele */
const avisosCurto = i => i.texto.length < 300 && i.texto.split('\n').length < 6 && !/<(table|img|iframe|video)\b/i.test(i.html);

function avisosLinha(i, estado){
  return `<li><button class="avisos-linha" id="avisos-${esc(i.id)}" data-acao="abrir" data-id="${esc(i.id)}" ${i.id === estado.aberto ? 'aria-current="true"' : ''}>
    <i class="avisos-ponto">${i.naoLido ? '<span class="so-leitor">Não lido</span>' : ''}</i>
    <b>${esc(i.titulo)}</b><time>${avisosQuando(i.quando)}</time>
    <span class="sub">${esc(avisosQuem(i))}</span>${estado.tipo === 'tudo' ? `<span class="tag">${AVISOS_TIPOS[i.tipo][1]}</span>` : ''}
    ${i.texto ? `<span class="sub avisos-resumo">${esc(i.texto.slice(0, 160))}</span>` : ''}</button></li>`;
}
function avisosParte(p){
  return `<li style="--nivel:${Math.min(p.nivel, 4)}"><p><b>${esc(p.autor ?? 'Autor não informado')}</b> <span class="sub">${p.quando ? dataBR(p.quando) : 'sem data'}</span></p>
    <div class="avisos-texto">${p.texto ? avisosComLinks(p.texto) : '<span class="sub">Sem texto.</span>'}</div>${avisosAnexos(p.anexos)}</li>`;
}
function avisosAberto(i){
  const mensagem = i.tipo === 'mensagem', partes = i.partes.length ? `<ol class="avisos-partes">${i.partes.map(avisosParte).join('')}</ol>` : '';
  const quando = i.quando ? `${i.tipo === 'forum' && i.respostas ? 'última resposta em ' : ''}${dataBR(i.quando)}` : 'sem data';
  const corpo = mensagem
    ? partes || `<p class="sub">O Canvas não trouxe o conteúdo desta conversa.${i.texto ? ' Só o começo da última mensagem está nesta cópia.' : ''}</p>${i.texto ? `<div class="avisos-texto">${avisosComLinks(i.texto)}</div>` : ''}`
    : `${i.html.trim() ? `<div ${avisosCurto(i) ? 'class="avisos-curto"' : ''}>${paginaSegura(i.html, i.titulo)}</div>` : '<p class="sub">Este item não tem texto no Canvas.</p>'}
      ${/<(video|audio)\b/i.test(i.html) ? '<p class="sub">Vídeo e áudio não tocam aqui. Para ver, abra no Canvas.</p>' : ''}
      ${avisosAnexos(i.anexos)}
      ${i.respostas ? `<h3>${i.respostas === 1 ? '1 resposta' : `${i.respostas} respostas`}</h3>${partes || `<p class="sub">${i.pendente ? 'O Canvas ainda não tinha preparado as respostas. Atualize de novo mais tarde ou abra no Canvas.' : 'As respostas não estão nesta cópia. Para ler, abra no Canvas.'}</p>`}` : ''}`;
  const fora = linkFora(i.url, 'Abrir no Canvas');
  return `<div class="topo"><button class="btn mini avisos-voltar" data-acao="voltar">${ic('esq')}Voltar</button><span class="sub">${AVISOS_TIPOS[i.tipo][1]}${i.naoLido ? ', não lido' : ''}</span>${fora.startsWith('<a') ? fora : ''}</div>
    <article><h2>${esc(i.titulo)}</h2><p class="sub">${esc(avisosQuem(i))} · ${quando}</p>${corpo}</article>`;
}
/* o que ficou de fora desta cópia, para a pessoa não achar que não existe */
function avisosNotas({ conversas, respostas, fechados, pendentes }, tipo){
  const n = (v, um, varios) => v === 1 ? `1 ${um}` : `${v} ${varios}`, notas = [], ver = t => tipo === 'tudo' || tipo === t;
  if (ver('mensagem')) {
    notas.push('Conversas arquivadas não entram.');
    if (conversas.total === null) notas.push('O Canvas não abriu as mensagens.');
    else if (conversas.total > conversas.lidas) notas.push(`Mensagens: mostrando as ${conversas.lidas} mais recentes de ${conversas.total}.`);
    if (fechados.mensagens) notas.push(`${n(fechados.mensagens, 'conversa não abriu', 'conversas não abriram')} por inteiro.`);
  }
  if (ver('aviso')) notas.push('Avisos: só os do último ano.');
  if (ver('aviso') && fechados.avisos) notas.push(`Avisos fechados em ${n(fechados.avisos, 'curso', 'cursos')}.`);
  if (ver('forum')) {
    if (fechados.foruns) notas.push(`Fóruns fechados em ${n(fechados.foruns, 'curso', 'cursos')}.`);
    if (pendentes) notas.push(`Respostas de ${n(pendentes, 'item', 'itens')} ainda não estavam prontas no Canvas.`);
    const pedidas = respostas.lidas + pendentes;
    if (respostas.total > pedidas) notas.push(`Respostas pedidas só nos ${pedidas} itens mais recentes de ${respostas.total}.`);
  }
  return notas.map(t => ` ${t}`).join('');
}

registrarTela({
  id: 'avisos', nome: 'Avisos e mensagens', grupo: 'Dia a dia', ordem: 20, modulo: 'avisos',
  icone: '<path d="M3 13 6 5h12l3 8v6H3v-6Z"/><path d="M3 13h5l1.5 3h5L16 13h5"/>',
  estado: { aberto: null, tipo: 'tudo', busca: '', naoLidos: false, limite: AVISOS_PASSO, rolagem: 0 },
  desenhar(dados, estado){
    const lista = filtrarAvisos(dados.itens, estado), n = contarAvisos(dados.itens, estado), item = dados.itens.find(i => i.id === estado.aberto);
    const sobra = lista.length - estado.limite;
    const filtros = `<div class="avisos-filtros ${item ? 'avisos-lendo' : ''}">
      <div class="seg" role="group" aria-label="Tipo">${Object.entries(AVISOS_TIPOS).map(([t, [nome]]) => `<button id="avisos-tipo-${t}" data-acao="tipo" data-tipo="${t}" aria-pressed="${estado.tipo === t}">${nome} <small>${n[t]}</small></button>`).join('')}</div>
      <label class="chave"><input type="checkbox" role="switch" id="avisos-nao-lidos" data-acao="naoLidos" ${estado.naoLidos ? 'checked' : ''}>Só não lidos</label></div>`;
    return [filtros, `<p class="sub avisos-nota ${item ? 'avisos-lendo' : ''}">Ler aqui não marca como lido no Canvas.<span>${avisosNotas(dados, estado.tipo)}</span></p>
      <div class="avisos-telas ${item ? 'avisos-lendo' : ''}">
        <section class="caixa avisos-lista" aria-label="Lista"><div class="topo"><input type="text" id="avisos-busca" data-acao="buscar" value="${esc(estado.busca)}" placeholder="Pesquisar título, texto, pessoa ou curso" aria-label="Pesquisar" autocomplete="off"></div>
          ${lista.length ? `<ul class="lista">${lista.slice(0, estado.limite).map(i => avisosLinha(i, estado)).join('')}</ul>`
            : dados.itens.length ? vazio('Nada encontrado', 'Mude a pesquisa ou os filtros.') : vazio('Nenhum aviso ou mensagem', 'O Canvas não trouxe nada nesta cópia.')}
          ${sobra > 0 ? `<div class="avisos-mais"><button class="btn" id="avisos-mais" data-acao="mais">Mostrar mais</button><span class="sub">${sobra === 1 ? 'falta 1' : `faltam ${sobra}`}</span></div>` : ''}</section>
        <section class="caixa avisos-item" aria-label="Item aberto">${item ? avisosAberto(item) : vazio('Nenhum item aberto', 'Escolha um na lista.')}</section>
      </div>`];
  },
  buscar: d => d.itens.map(i => ({ titulo: i.titulo, quando: i.quando, item: i.id,
    detalhe: [AVISOS_TIPOS[i.tipo][1], i.de, i.curso, dataBR(i.quando, false)].filter(Boolean).join(', '),
    texto: [i.tipo === 'mensagem' && i.partes.length ? '' : i.texto, ...(i.pessoas ?? []), ...i.partes.flatMap(p => [p.autor, p.texto]), ...[i, ...i.partes].flatMap(p => (p.anexos ?? []).map(a => a.nome))].filter(Boolean).join('\n') })),
  abrirItem(id, estado, d){
    const n = d.itens.findIndex(i => i.id === id);
    if (n < 0) return;
    Object.assign(estado, { aberto: id, tipo: 'tudo', busca: '', naoLidos: false, rolagem: 0, limite: Math.max(AVISOS_PASSO, Math.ceil((n + 1) / AVISOS_PASSO) * AVISOS_PASSO) });
    return `#${CSS.escape(`avisos-${id}`)}`;
  },
  acoes: {
    /* no celular a lista e o item são duas telas: guarda e devolve a posição da lista */
    abrir(el, estado){
      if (avisosEstreita()) { estado.rolagem = scrollY; requestAnimationFrame(() => scrollTo(0, 0)); }
      estado.aberto = el.dataset.id;
    },
    voltar(el, estado){ estado.aberto = null; requestAnimationFrame(() => scrollTo(0, estado.rolagem)); },
    tipo(el, estado){ estado.tipo = el.dataset.tipo; estado.limite = AVISOS_PASSO; },
    naoLidos(el, estado){ estado.naoLidos = el.checked; estado.limite = AVISOS_PASSO; },
    buscar(el, estado){ estado.busca = el.value; estado.limite = AVISOS_PASSO; },
    mais(el, estado){ estado.limite += AVISOS_PASSO; }
  }
});
if (typeof module !== 'undefined') module.exports = { filtrarAvisos, contarAvisos, avisosQuando, avisosComLinks };
