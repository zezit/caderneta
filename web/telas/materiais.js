/* Materiais: módulos, páginas e arquivos de cada curso, com download a pedido. */
if (typeof registrarTela === 'undefined') globalThis.registrarTela = () => {};
const Materiais = (() => {
  const MB = 1024 ** 2, MAXIMO = 500 * MB, POR_VEZ = 200, PARTE = 200, AUSENTE = 'Não informado';
  const FAIXAS = [[MB, 'Até 1 MB'], [10 * MB, '1 a 10 MB'], [100 * MB, '10 a 100 MB'], [Infinity, 'Mais de 100 MB']];
  const TIPOS = {pagina:'Página', arquivo:'Arquivo', link:'Link', ferramenta:'Ferramenta', tarefa:'Tarefa', teste:'Teste', discussao:'Discussão', outro:'Item'};
  const TELA = 'https://pucminas.instructure.com';

  /* ---------- contas, sem tela ---------- */
  function tamanho(n) {
    if (n == null) return AUSENTE;
    let i = 0;
    while (n >= 1024 && i < 3) { n /= 1024; i++; }
    return `${(n < 10 ? Math.round(n * 10) / 10 : Math.round(n)).toLocaleString('pt-BR')} ${['B', 'KB', 'MB', 'GB'][i]}`;
  }
  const faixa = n => n == null ? AUSENTE : FAIXAS.find(([max]) => n <= max)[1];
  /* o professor pode trocar o arquivo por outro do mesmo tamanho: a data também conta */
  const igual = (a, copia) => (a.tamanho == null || a.tamanho === copia.tamanho) && !(a.quando && copia.quando && a.quando > copia.quando);
  const situacao = (a, baixados) => baixados[a.id] ? (igual(a, baixados[a.id]) ? 'pronto' : 'mudou') : a.bloqueado ? 'bloqueado' : a.tamanho > MAXIMO ? 'grande' : 'falta';
  function aBaixar(arquivos, baixados) {
    const l = arquivos.filter(a => a.tamanho != null && !a.bloqueado && a.tamanho <= MAXIMO && ['falta', 'mudou'].includes(situacao(a, baixados)));
    const agora = l.slice(0, POR_VEZ);
    return {ids: agora.map(a => a.id), total: agora.reduce((s, a) => s + a.tamanho, 0), resto: l.length - agora.length};
  }
  /* o texto sem acento de cada objeto é feito uma vez só: refazer a cada tecla custa caro */
  const semAcento = new WeakMap();
  const textoDe = (o, norm, ...v) => { if (!semAcento.has(o)) semAcento.set(o, norm(v.join('\n'))); return semAcento.get(o); };
  /* módulo cujo nome combina aparece inteiro */
  function procurar(curso, texto, norm) {
    const q = norm(texto.trim()), tem = (o, ...v) => !q || textoDe(o, norm, ...v).includes(q);
    const modulos = curso.modulos.map(m => tem(m, m.nome) ? m : {...m, itens: m.itens.filter(i => tem(i, i.titulo)), so_itens:true}).filter(m => m.itens.length || !m.so_itens);
    return {modulos, itens: modulos.reduce((s, m) => s + m.itens.length, 0), paginas: curso.paginas.filter(p => tem(p, p.titulo, p.texto)), arquivos: curso.arquivos.filter(a => tem(a, a.nome))};
  }
  /* os primeiros itens, na ordem dos módulos; módulo vazio não gasta o limite */
  function cortar(modulos, limite) {
    const r = [];
    let mostrados = 0;
    for (const m of modulos) {
      if (limite <= 0 && m.itens.length) break;
      const itens = m.itens.slice(0, limite);
      r.push({...m, itens});
      mostrados += itens.length;
      limite -= itens.length;
    }
    return {modulos:r, mostrados};
  }
  function trecho(texto, q, norm) {
    const plano = texto.normalize('NFC').replace(/\s+/g, ' '), i = q.trim() ? norm(plano).indexOf(norm(q.trim())) : -1, de = i > 60 ? i - 40 : 0;
    return (de ? '…' : '') + plano.slice(de, de + 140) + (plano.length > de + 140 ? '…' : '');
  }

  /* ---------- peças ---------- */
  const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;
  /* sem disabled: o botão continua com o foco enquanto baixa. O id passa para o Abrir quando termina */
  const espera = () => STATUS.rodando ? 'aria-disabled="true"' : '';
  const abrir = (id, nome, chave) => `<a class="btn mini" ${chave ? `id="${chave}"` : ''} href="/api/arquivo/${id}" target="_blank" rel="noopener" aria-label="Abrir ${esc(nome)}">Abrir</a>`;
  const baixar = (id, nome, chave, rotulo = 'Baixar') => `<button class="btn mini" data-acao="baixar" data-id="${id}" id="${chave}" aria-label="${rotulo} ${esc(nome)}" ${espera()}>${rotulo}</button>`;
  function acaoDoArquivo(a, lugar = a.id) {
    const s = situacao(a, ARQUIVOS), chave = `mat-b-${lugar}`;
    return s === 'pronto' ? abrir(a.id, a.nome, chave) : s === 'mudou' ? abrir(a.id, a.nome) + baixar(a.id, a.nome, chave, 'Atualizar') : s === 'bloqueado' ? '<span class="tag">Bloqueado</span>'
      : s === 'grande' ? `<span class="sub" title="Passa de 500 MB">${linkFora(`${TELA}/files/${a.id}`, 'No Canvas')}</span>` : baixar(a.id, a.nome, chave);
  }
  function andamento(dados, estado) {
    if (estado.recusa) return bloco({tipo:'erro', t:'O download não começou.', s:estado.recusa});
    if (STATUS.tarefa !== 'baixar') return '';
    const b = STATUS.baixar;
    if (STATUS.rodando) return b
      ? bloco({tipo:'aviso', t:`Baixando ${Math.min(b.feitos + 1, b.total)} de ${b.total}.`, s:b.nome ? `${b.nome}, ${tamanho(b.recebido)}${b.tamanho ? ` de ${tamanho(b.tamanho)}` : ''}` : 'Terminando…'})
      : bloco({tipo:'aviso', t:'Abrindo o Canvas…', s:'O download começa em instantes.'});
    if (STATUS.erro) return bloco({tipo:'erro', t:'O download não terminou.', s:STATUS.erro});
    const nome = f => f.nome || dados.cursos.flatMap(c => c.arquivos).find(a => a.id === f.id)?.nome || `Arquivo ${f.id}`;
    if (b?.falhas.length) return bloco({tipo:'erro', t:b.total === 1 ? 'O arquivo não foi baixado.' : `${b.falhas.length} de ${b.total} arquivos ${b.falhas.length === 1 ? 'não foi baixado' : 'não foram baixados'}.`, s:b.falhas.map(f => `${nome(f)}: ${f.mensagem}`).join('. ')});
    return b && estado.pediu ? bloco({tipo:'ok', t:b.total === 1 ? 'Arquivo baixado.' : `${b.total} arquivos baixados.`, s:'Ficam só neste computador, na pasta data/arquivos.'}) : '';
  }
  const nada = (busca, titulo) => busca.trim() ? vazio('Nada com essa pesquisa', 'Apague o texto ou veja as outras abas.') : vazio(titulo, '');

  const numero = n => n.toLocaleString('pt-BR');
  const mais = (mostrados, total, nome) => total > PARTE ? `<div class="materiais-mais"><span class="sub" ${mostrados < total ? '' : 'id="mat-mais" tabindex="-1"'}>${numero(mostrados)} de ${numero(total)} ${nome}</span>${mostrados < total ? `<button class="btn" data-acao="mais" id="mat-mais">Mostrar mais ${Math.min(PARTE, total - mostrados)}</button>` : ''}</div>` : '';
  /* tabela() desenha tudo o que recebe. A primeira passada, sem células, filtra, ordena e monta os menus sobre todas as linhas;
     a segunda desenha só a parte à mostra */
  function tabelaEmPartes(nome, colunas, linhas, semNada, limite) {
    if (linhas.length <= limite) { const r = tabela(nome, colunas, linhas, semNada); return r.html + mais(r.total, r.total, 'arquivos'); }
    const todas = [];
    tabela(nome, colunas.map((c, i) => ({...c, celula: l => { if (!i) todas.push(l); return ''; }})), linhas, semNada);
    const menus = {...MENUS}, r = tabela(nome, colunas, todas.slice(0, limite), semNada);
    Object.assign(MENUS, menus);
    return r.html + mais(r.total, todas.length, 'arquivos');
  }

  function abaModulos(curso, achados, estado) {
    const porId = new Map(curso.arquivos.map(a => [a.id, a]));
    const parte = cortar(achados.modulos, estado.mostrar);
    const linha = (i, lugar) => {
      if (i.tipo === 'titulo') return `<li class="materiais-titulo">${esc(i.titulo)}</li>`;
      const arquivo = i.tipo === 'arquivo' && porId.get(i.alvo);
      const nome = i.tipo === 'pagina' ? `<button class="materiais-link" data-acao="pagina" data-id="${esc(i.alvo)}">${esc(i.titulo)}</button>` : i.tipo === 'arquivo' ? esc(i.titulo) : linkFora(i.alvo, i.titulo);
      return `<li><span class="materiais-nome">${nome}</span><span class="sub">${TIPOS[i.tipo]}${arquivo && arquivo.tamanho != null ? `, ${tamanho(arquivo.tamanho)}` : ''}</span><span class="materiais-acao">${arquivo ? acaoDoArquivo(arquivo, lugar) : i.bloqueado ? '<span class="tag">Bloqueado</span>' : ''}</span></li>`;
    };
    const h = parte.modulos.map((m, n) => `<section class="materiais-modulo"><h3>${esc(m.nome)}</h3>${m.itens.length ? `<ul>${m.itens.map((i, k) => linha(i, `${n}-${k}`)).join('')}</ul>` : `<p class="sub">${m.fechado ? 'O professor fechou este módulo.' : 'Módulo sem itens.'}</p>`}</section>`).join('');
    return h ? h + mais(parte.mostrados, achados.itens, 'itens') : nada(estado.busca, 'Nenhum módulo neste curso');
  }
  const FALTA = {fechada:'Fechada pelo professor', limite:'Texto não copiado, veja no Canvas'};
  function abaPaginas(curso, achados, estado) {
    const p = curso.paginas.find(x => x.id === estado.pagina);
    const noCanvas = x => linkFora(`${TELA}/courses/${curso.id}/pages/${encodeURIComponent(x.id)}`, 'Abrir no Canvas');
    if (p) return `<div class="materiais-pagina"><div class="materiais-volta"><button class="btn mini" data-acao="voltar">${ic('esq')}Páginas</button><span class="sub">${p.quando ? `Atualizada em ${dataBR(p.quando)}` : 'Sem data'}</span>${noCanvas(p)}</div><h2>${esc(p.titulo)}</h2>
      ${p.falta ? vazio(FALTA[p.falta], '') : p.texto || p.html ? paginaSegura(p.html, p.titulo) : vazio('Página em branco', '')}</div>`;
    return achados.paginas.length ? `<ul class="lista materiais-paginas">${achados.paginas.map(x => `<li><button class="item" data-acao="pagina" data-id="${esc(x.id)}"><span><b>${esc(x.titulo)}</b><span class="sub">${esc(FALTA[x.falta] ?? (trecho(x.texto, estado.busca, Tabela.norm) || 'Página sem texto'))}</span></span><span class="sub">${x.quando ? dataBR(x.quando, false) : 'Sem data'}</span></button></li>`).join('')}</ul>` : nada(estado.busca, 'Nenhuma página neste curso');
  }
  const onde = a => a.pasta ?? (a.origem === 'modulo' ? 'Em um módulo' : a.origem === 'pagina' ? 'Em uma página' : AUSENTE);
  const mes = a => a.quando ? `${a.quando.slice(5, 7)}/${a.quando.slice(0, 4)}` : 'Sem data';
  function abaArquivos(curso, achados, estado) {
    if (!curso.arquivos.length) return nada('', 'Nenhum arquivo neste curso');
    return tabelaEmPartes(`materiais-${curso.id}`, [
      {id:'nome', nome:'Arquivo', largura:240, classe:'materiais-quebra', valor:a => a.nome, celula:a => esc(a.nome)},
      {id:'acao', nome:'Ação', fixa:true, classe:'materiais-acao', celula:a => acaoDoArquivo(a)},
      {id:'tipo', nome:'Tipo', largura:110, valor:a => a.tipo, celula:a => esc(a.tipo)},
      {id:'tamanho', nome:'Tamanho', largura:110, valor:a => faixa(a.tamanho), ordem:a => a.tamanho ?? -1, ordemValor:v => FAIXAS.findIndex(f => f[1] === v), celula:a => `<span class="${a.tamanho == null ? 'sub' : ''}">${tamanho(a.tamanho)}</span>`},
      {id:'pasta', nome:'Onde', largura:130, valor:a => onde(a) || 'Pasta principal', celula:a => `<span class="${a.pasta ? '' : 'sub'}">${esc(onde(a) || 'Pasta principal')}</span>`},
      {id:'quando', nome:'Atualizado', largura:112, valor:mes, ordem:a => a.quando ?? '', ordemValor:v => +v.split('/').reverse().join('') || 0, celula:a => a.quando ? dataBR(a.quando, false) : '<span class="sub">Sem data</span>'}
    ], achados.arquivos, nada(estado.busca, 'Nada com esses filtros'), estado.mostrar);
  }

  const abaAberta = (abas, escolhida) => escolhida ?? (abas.find(a => a[2]) ?? abas[0])[0];

  function desenhar(dados, estado) {
    if (!dados.cursos.length) return ['', vazio('Nenhum curso ativo no Canvas', '')];
    const curso = dados.cursos.find(c => c.id === estado.curso) ?? dados.cursos[0], achados = procurar(curso, estado.busca, Tabela.norm);
    const lote = aBaixar(curso.arquivos, ARQUIVOS);
    const abas = [['modulos', 'Módulos', achados.itens], ['paginas', 'Páginas', achados.paginas.length], ['arquivos', 'Arquivos', achados.arquivos.length]];
    const fechado = curso.fechado.length ? `O professor fechou ${new Intl.ListFormat('pt-BR').format(curso.fechado)} neste curso.${curso.fechado.includes('Arquivos') ? ' Aqui aparecem os arquivos citados nos módulos e nas páginas.' : ''}` : '';
    const sem = curso.sem_acesso ? `${plural(curso.sem_acesso, 'arquivo citado', 'arquivos citados')} em páginas não ${curso.sem_acesso === 1 ? 'abre' : 'abrem'} para você.` : '';
    const semTexto = curso.paginas.filter(p => p.falta === 'limite').length;
    const corte = semTexto ? `${plural(semTexto, 'página ficou', 'páginas ficaram')} sem o texto: o app copia até 300 páginas por atualização, divididas entre os cursos, começando pelas mais novas de cada um.` : '';
    const nota = [fechado, sem, corte].filter(Boolean).join(' ');
    const aba = abaAberta(abas, estado.aba);
    const corpo = {modulos:abaModulos, paginas:abaPaginas, arquivos:abaArquivos}[aba](curso, achados, estado);
    return ['', `${andamento(dados, estado)}<div class="materiais">
      <nav class="caixa materiais-cursos" aria-label="Cursos"><ul class="lista rolagem">${dados.cursos.map(c => `<li><button class="item" data-acao="curso" data-id="${c.id}" id="mat-c-${c.id}" aria-pressed="${c === curso}"><span><b title="${esc(c.nome)}">${esc(c.nome)}</b><span class="sub">${esc(c.semestre || 'Sem semestre')}, ${plural(c.arquivos.length, 'arquivo', 'arquivos')}</span></span></button></li>`).join('')}</ul></nav>
      <section class="caixa materiais-curso" aria-label="${esc(curso.nome)}"><div class="topo"><h2>${esc(curso.nome)}</h2><input type="text" id="mat-busca" data-acao="buscar" value="${esc(estado.busca)}" placeholder="Pesquisar neste curso" aria-label="Pesquisar neste curso" autocomplete="off"></div>
        <div class="materiais-barra"><div class="seg" role="group" aria-label="O que mostrar">${abas.map(([k, n, q]) => `<button data-acao="aba" data-id="${k}" id="mat-a-${k}" aria-pressed="${aba === k}">${n} <small>${q}</small></button>`).join('')}</div>
          ${aba === 'arquivos' && lote.ids.length ? `<button class="btn" data-acao="todos" id="mat-todos" ${espera()}>Baixar ${lote.resto ? `${lote.ids.length} de ${lote.ids.length + lote.resto}` : `todos deste curso (${lote.ids.length})`}, ${tamanho(lote.total)}</button>` : aba === 'arquivos' && curso.arquivos.some(a => ARQUIVOS[a.id]) ? '<span class="sub" id="mat-todos" tabindex="-1">Nada novo para baixar</span>' : ''}</div>
        ${nota ? `<p class="sub materiais-nota">${esc(nota)}</p>` : ''}${corpo}</section></div>`];
  }

  function pedir(ids, estado) {
    if (STATUS.rodando) return;
    Object.assign(estado, {pediu:true, recusa:''});
    iniciar('baixar', {ids}).then(codigo => {
      if (codigo === 202) return;
      estado.recusa = codigo === 409 ? 'Espere a tarefa atual terminar e tente de novo.' : 'O app não aceitou o pedido. Recarregue a página.';
      window.desenhar();
    });
  }
  /* busca geral: páginas, arquivos (também pelo título que têm nos módulos), links e os próprios módulos */
  function buscar(dados) {
    return dados.cursos.flatMap(c => {
      const onde = [c.nome, c.semestre].filter(Boolean).join(', '), itens = c.modulos.flatMap(m => m.itens);
      const nomes = id => itens.filter(i => i.tipo === 'arquivo' && i.alvo === id).map(i => i.titulo).join('\n');
      return [...c.paginas.map(p => ({titulo:p.titulo, detalhe:`Página, ${onde}`, texto:p.texto, quando:p.quando, item:{curso:c.id, pagina:p.id}})),
        ...c.arquivos.map(a => ({titulo:a.nome, detalhe:[a.tipo, onde, a.pasta].filter(Boolean).join(', '), texto:nomes(a.id), quando:a.quando, item:{curso:c.id, arquivo:a.id, nome:a.nome}})),
        ...c.modulos.map(m => ({titulo:m.nome, detalhe:`Módulo, ${onde}`, item:{curso:c.id, modulo:m.nome}})),
        ...itens.filter(i => !['titulo', 'pagina', 'arquivo'].includes(i.tipo)).map(i => ({titulo:i.titulo, detalhe:`${TIPOS[i.tipo]}, ${onde}`, item:{curso:c.id, modulo:i.titulo}}))];
    });
  }
  function abrirItem({curso, pagina, arquivo, nome, modulo}, estado, dados) {
    const c = dados.cursos.find(c => c.id === curso);
    if (!c || pagina && !c.paginas.some(p => p.id === pagina) || arquivo && !c.arquivos.some(a => a.id === arquivo)) return;
    delete TAB[`materiais-${curso}`];                           /* um filtro antigo esconderia a linha */
    Object.assign(estado, {curso, aba:pagina ? 'paginas' : arquivo ? 'arquivos' : 'modulos', pagina:pagina ?? null, busca:pagina ? '' : nome ?? modulo, recusa:'', mostrar:PARTE});
    return arquivo ? `:is(#mat-b-${arquivo}, [href="/api/arquivo/${arquivo}"])` : undefined;
  }
  const doEstado = (dados, estado) => dados.cursos.find(c => c.id === estado.curso) ?? dados.cursos[0];
  const acoes = {
    curso(el, e) { Object.assign(e, {curso:+el.dataset.id, aba:null, pagina:null, recusa:'', mostrar:PARTE}); },
    aba(el, e) { Object.assign(e, {aba:el.dataset.id, pagina:null, recusa:'', mostrar:PARTE}); },
    buscar(el, e) { Object.assign(e, {busca:el.value, pagina:null, mostrar:PARTE}); },
    pagina(el, e) { Object.assign(e, {aba:'paginas', pagina:el.dataset.id}); },
    mais(el, e) { e.mostrar += PARTE; },
    voltar(el, e) { e.pagina = null; },
    baixar(el, e) { pedir([+el.dataset.id], e); },
    todos(el, e, dados) { pedir(aBaixar(doEstado(dados, e).arquivos, ARQUIVOS).ids, e); }
  };
  return {tamanho, faixa, situacao, aBaixar, procurar, trecho, abaAberta, desenhar, acoes, buscar, abrirItem};
})();
registrarTela({
  id:'materiais', nome:'Materiais', grupo:'Dia a dia', ordem:30, modulo:'materiais',
  icone:'<path d="M4 6a2 2 0 0 1 2-2h4l2 3h6a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2Z"/>',
  estado:{curso:null, aba:null, busca:'', pagina:null, pediu:false, recusa:'', mostrar:200},
  desenhar:Materiais.desenhar, acoes:Materiais.acoes, buscar:Materiais.buscar, abrirItem:Materiais.abrirItem
});
if (typeof module !== 'undefined') module.exports = Materiais;
