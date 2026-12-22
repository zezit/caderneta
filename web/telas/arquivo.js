/* Cursos anteriores: o histórico do Canvas. Nada é baixado sem clique; a rota /api/baixar é do servidor. */
if (typeof registrarTela === 'undefined') { globalThis.registrarTela = () => {}; Object.assign(globalThis, require('../modulos.js')); }

const ARQUIVO_SITUACOES = {corrigida:['Corrigida', 'ok'], entregue:['Entregue, sem correção', ''], dispensada:['Dispensada', ''],
  sem_entrega:['Não pede entrega', ''], nao_entregue:['Sem entrega registrada', 'warn']};
const ARQUIVO_ABAS = {arquivos:'arquivos', atividades:'atividades', modulos:'módulos'};
const ARQUIVO_POR_PEDIDO = 200;
/* baixados: null enquanto não perguntou ao servidor */
const ARQUIVO_ESTADO = {aberto:null, aba:'atividades', baixados:null, baixando:null, aviso:null, rolagem:0};

const arquivoDecimal = n => n.toLocaleString('pt-BR', {maximumFractionDigits:2});
const arquivoQuantos = (n, um, varios) => `${n.toLocaleString('pt-BR')} ${n === 1 ? um : varios}`;
function arquivoTamanho(bytes){
  if (bytes == null) return 'Não informado';
  const unidades = ['bytes', 'KB', 'MB', 'GB'], arredondar = v => v < 10 ? Math.round(v * 10) / 10 : Math.round(v);
  let v = bytes, i = 0;
  while (arredondar(v) >= 1024 && i < 3) { v /= 1024; i++; }
  return `${arquivoDecimal(arredondar(v))} ${unidades[i]}`;
}
const arquivoSoma = arquivos => ({bytes: arquivos.reduce((s, a) => s + (a.tamanho ?? 0), 0), semTamanho: arquivos.filter(a => a.tamanho == null).length});
const arquivoTotais = cursos => { const l = cursos.flatMap(c => c.arquivos); return {cursos: cursos.length, arquivos: l.length, ...arquivoSoma(l)}; };
/* o que os botões de baixar vários pedem: tudo que o professor não bloqueou e ainda não está guardado */
function arquivoPendentes(arquivos, baixados){
  const l = [...new Map(arquivos.map(a => [a.id, a])).values()].filter(a => !a.bloqueado && !baixados?.[a.id]);
  return {ids: l.map(a => a.id), ...arquivoSoma(l)};
}
const arquivoRotulo = (p, texto) => `${texto} (${arquivoQuantos(p.ids.length, 'arquivo', 'arquivos')}, ${!p.semTamanho ? arquivoTamanho(p.bytes) : p.bytes ? `mais de ${arquivoTamanho(p.bytes)}` : 'tamanho não informado'})`;
const arquivoBlocos = ids => Array.from({length: Math.ceil(ids.length / ARQUIVO_POR_PEDIDO)}, (_, i) => ids.slice(i * ARQUIVO_POR_PEDIDO, (i + 1) * ARQUIVO_POR_PEDIDO));
const arquivoFechados = cursos => Object.entries(ARQUIVO_ABAS).map(([aba, nome]) => [nome, cursos.filter(c => c.fechado.includes(aba)).length])
  .filter(([, n]) => n).map(([nome, n]) => `${nome} em ${arquivoQuantos(n, 'curso', 'cursos')}`).join(', ');
const arquivoRecusa = status => status === 0 ? {tipo:'erro', t:'O app foi fechado.', s:'Abra de novo e recarregue esta página.'}
  : status === 404 ? {tipo:'erro', t:'Esta versão do app ainda não baixa arquivos.', s:'Atualize o app e abra de novo.'}
  : status === 409 ? {tipo:'aviso', t:'O app está ocupado com outra tarefa.', s:'Espere a atualização ou o download atual terminar e clique de novo.'}
  : {tipo:'erro', t:'O pedido de download não foi aceito.', s:`O app respondeu com erro ${status}. Tente de novo.`};

/* coluna que mostra texto, mas ordena pelo número; ausente vem antes de zero */
function arquivoNumero(id, nome, largura, linhas, numero, texto){
  const valor = l => texto(numero(l), l), mapa = new Map(linhas.map(l => [valor(l), numero(l) ?? -1]));
  return {id, nome, largura, classe:'num', valor, ordem: l => numero(l) == null ? '' : Math.round(numero(l) * 100), ordemValor: v => mapa.get(v) ?? -1,
    celula: l => numero(l) == null ? `<span class="sub">${esc(valor(l))}</span>` : esc(valor(l))};
}
const arquivoData = (nome, ausente) => {
  const texto = l => l.quando ? dataBR(l.quando, false) : ausente;
  return {id:'quando', nome, largura:120, valor:texto, ordem: l => l.quando ?? '', ordemValor: v => Number(v.split('/').reverse().join('')) || 0,
    celula: l => l.quando ? texto(l) : `<span class="sub">${ausente}</span>`};
};

/* ---------- download ---------- */
async function arquivoLerBaixados(){
  try {
    const r = await fetch('/api/arquivos');
    if (r.ok) ARQUIVO_ESTADO.baixados = await r.json();
    if (r.ok && typeof ARQUIVOS !== 'undefined') ARQUIVOS = ARQUIVO_ESTADO.baixados;      /* a mesma lista de Materiais e da busca */
  } catch {}                                                    /* sem resposta: vale o que já se sabia */
  ARQUIVO_ESTADO.baixados ??= {};
}
const arquivoRedesenhar = () => { if (location.hash === '#arquivo') desenhar(); };
/* o servidor baixa em segundo plano: espera terminar antes do próximo pedido */
async function arquivoEsperar(aoAndar){
  for (let falhas = 0;;) {
    await new Promise(f => setTimeout(f, 1000));
    let s;
    try { s = await (await fetch('/api/status')).json(); falhas = 0; } catch (erro) { if (++falhas > 2) throw erro; continue; }
    if (!s.rodando) return s;
    aoAndar(s.baixar?.feitos ?? 0);
  }
}
async function arquivoBaixar(ids){
  const e = ARQUIVO_ESTADO;
  if (e.baixando || !ids.length) return;
  const lote = e.baixando = {feitos:0, total:ids.length}; e.aviso = null;
  const falhas = [];
  let prontos = 0, parou = null;
  try {
    for (const bloco of arquivoBlocos(ids)) {
      const r = await enviar('/api/baixar', {ids:bloco});
      if (!r.ok) { parou = arquivoRecusa(r.status); break; }
      const s = await arquivoEsperar(n => { if (lote.feitos !== prontos + n) { lote.feitos = prontos + n; arquivoRedesenhar(); } });
      if (e.baixando !== lote) return;                           /* a conta mudou: o resto era da outra */
      if (s.erro) { parou = {tipo:'erro', t:'O download não terminou.', s:s.erro}; break; }
      falhas.push(...(s.baixar?.falhas ?? []));
      prontos += bloco.length;
    }
  } catch { parou = {tipo:'erro', t:'O app não respondeu.', s:'Confira se ele ainda está aberto no terminal e tente de novo.'}; }
  await arquivoLerBaixados();
  e.baixando = null;
  const lista = falhas.slice(0, 5).map(f => `${f.nome || `Arquivo ${f.id}`}: ${f.mensagem}`).join('. ') + (falhas.length > 5 ? `. E mais ${falhas.length - 5}` : '');
  e.aviso = parou ? {...parou, s: prontos ? `${parou.s} ${prontos} de ${ids.length} já tinham sido pedidos.` : parou.s}
    : falhas.length ? {tipo:'aviso', t:`${arquivoQuantos(falhas.length, 'arquivo não foi baixado', 'arquivos não foram baixados')}.`, s:lista}
    : {tipo:'ok', t:`${arquivoQuantos(ids.length, 'arquivo guardado', 'arquivos guardados')}.`, s:'Dentro do curso, use Abrir para ver a cópia que está neste computador.'};
  arquivoRedesenhar();
}

/* ---------- tela ---------- */
const arquivoMedia = n => n == null ? 'Sem média' : arquivoDecimal(n);
function arquivoColunas(linhas, disciplinas){
  const contagem = (lista, aba = lista) => [l => l.fechado.includes(aba) && !l[lista].length ? null : l[lista].length, n => n == null ? 'Fechado' : String(n)];
  return [
    {id:'semestre', nome:'Semestre', largura:104, valor:l => l.semestre || 'Sem semestre', celula:l => l.semestre ? esc(l.semestre) : '<span class="sub">Sem semestre</span>'},
    {id:'nome', nome:disciplinas ? 'Disciplina' : 'Espaço', largura:240, valor:l => l.nome, celula:l => `<button class="arquivo-abrir" id="arquivo-c-${l.id}" data-acao="abrir" data-id="${l.id}">${esc(l.nome)}</button>`},
    ...(disciplinas ? [arquivoNumero('media', 'Média', 96, linhas, l => l.media, arquivoMedia), arquivoNumero('atividades', 'Atividades', 104, linhas, ...contagem('atividades')),
      arquivoNumero('entregues', 'Entregas', 96, linhas, ...contagem('entregues', 'atividades'))] : []),
    arquivoNumero('arquivos', 'Arquivos', 96, linhas, ...contagem('arquivos')),
    arquivoNumero('tamanho', 'Tamanho', 104, linhas, l => l.arquivos.some(a => a.tamanho != null) ? arquivoSoma(l.arquivos).bytes : null,
      (n, l) => n != null || l.arquivos.length ? arquivoTamanho(n) : l.fechado.includes('arquivos') ? 'Fechado' : 'Sem arquivos')
  ];
}
/* andamento, botão ou aviso de que não falta nada; vale para um curso ou para todos */
const arquivoVarios = (id, arquivos, e, texto) => {
  const p = arquivoPendentes(arquivos, e.baixados), b = e.baixando;
  return b ? `<span class="sub" role="status">Baixando ${Math.min(b.feitos, b.total)} de ${b.total}…</span>`
    : p.ids.length ? `<button class="btn" id="arquivo-${id}" data-acao="${id}">${arquivoRotulo(p, texto)}</button>` : `<span class="sub">${id === 'entregas' ? 'Nenhuma entrega nova para baixar.' : 'Nada novo para baixar aqui.'}</span>`;
};
const arquivoEntregues = d => d.cursos.flatMap(c => c.entregues);
function arquivoLista(d, e){
  const disciplinas = d.cursos.filter(c => c.disciplina), outros = d.cursos.filter(c => !c.disciplina), t = d.totais, fechados = arquivoFechados(d.cursos);
  const { semTamanho } = arquivoTotais(d.cursos);
  const secao = (nome, titulo, sub, linhas, sao) => {
    if (!linhas.length) return '';
    const tab = tabela(nome, arquivoColunas(linhas, sao), linhas, vazio('Nada com esses filtros', 'Apague algum filtro para ver a lista.'));
    return `<section class="caixa"><div class="topo"><h2>${titulo}</h2><span class="sub">${tab.total < linhas.length ? `${tab.total} de ${linhas.length}` : sub}</span></div>${tab.html}</section>`;
  };
  return `${e.aviso ? bloco(e.aviso) : ''}<div class="arquivo-guardar"><p class="sub">O acesso a cursos antigos pode acabar, então vale baixar o que você quiser guardar.</p>
      ${t.entregues ? arquivoVarios('entregas', arquivoEntregues(d), e, 'Baixar minhas entregas de todos os cursos') : ''}</div>
    <div class="numeros tres">
      <div><span class="sub">Disciplinas</span><strong>${disciplinas.length}</strong><span class="sub">${outros.length ? `mais ${arquivoQuantos(outros.length, 'outro espaço', 'outros espaços')}` : 'concluídas no Canvas'}</span></div>
      <div><span class="sub">Arquivos</span><strong>${t.arquivos.toLocaleString('pt-BR')}</strong><span class="sub">na aba Arquivos e nos módulos</span></div>
      <div><span class="sub">Tamanho</span><strong>${arquivoTamanho(t.bytes)}</strong><span class="sub">${semTamanho ? `sem contar ${arquivoQuantos(semTamanho, 'arquivo', 'arquivos')} de tamanho não informado` : 'somando todos'}</span></div></div>`
    + secao('arquivo', 'Disciplinas', 'média do Canvas, que pode diferir da nota final do SGA', disciplinas, true)
    + secao('arquivo-outros', 'Outros espaços', 'sem nota e sem atividade', outros, false)
    + (fechados ? `<p class="estado quebra">O Canvas não abre mais: ${fechados}. Arquivos citados nos módulos ainda aparecem.</p>` : '');
}

function arquivoAtividades(c){
  return tabela('arquivo-atividades', [
    {id:'nome', nome:'Atividade', largura:240, valor:l => l.nome, celula:l => `<span class="arquivo-nome">${esc(l.nome)}</span>`},
    arquivoData('Prazo', 'Sem prazo'),
    arquivoNumero('nota', 'Nota', 90, c.atividades, l => l.nota, n => n == null ? 'Sem nota' : arquivoDecimal(n)),
    arquivoNumero('valor', 'Valor', 90, c.atividades, l => l.valor, n => n == null ? 'Sem valor' : arquivoDecimal(n)),
    {id:'situacao', nome:'Situação', largura:130, valor:l => ARQUIVO_SITUACOES[l.situacao][0], celula:l => `<span class="tag ${ARQUIVO_SITUACOES[l.situacao][1]}">${ARQUIVO_SITUACOES[l.situacao][0]}</span>`}
  ], c.atividades, vazio('Nada com esses filtros', 'Apague algum filtro para ver as atividades.')).html;
}
function arquivoArquivos(c, e, lista = 'arquivos'){
  const linhas = c[lista], suas = lista === 'entregues';
  const situacao = l => e.baixados?.[l.id] ? 'Baixado' : l.bloqueado ? 'Bloqueado' : 'Só no Canvas';
  const acao = l => e.baixados?.[l.id] ? `<a class="btn mini arquivo-ver" id="arquivo-f-${l.id}" href="/api/arquivo/${l.id}" target="_blank" rel="noopener">Abrir</a>`
    : `<button class="btn mini" id="arquivo-f-${l.id}" data-acao="baixar" data-id="${l.id}" aria-label="Baixar ${esc(l.nome)}" ${l.bloqueado || e.baixando ? 'disabled' : ''}>Baixar</button>`;
  return `<div class="arquivo-todos">${arquivoVarios('todos', linhas, e, suas ? 'Baixar todas as minhas entregas deste curso' : 'Baixar todos deste curso')}</div>` + tabela(`arquivo-${lista}`, [
    {id:'acao', nome:'Ação', fixa:true, celula:acao},
    {id:'nome', nome:'Arquivo', largura:suas ? 200 : 240, valor:l => l.nome, celula:l => `<span class="arquivo-nome">${esc(l.nome)}</span>`},
    ...(suas ? [{id:'atividade', nome:'Atividade', largura:200, valor:l => l.atividade, celula:l => `<span class="arquivo-nome">${esc(l.atividade)}</span>`}] : []),
    {id:'tipo', nome:'Tipo', largura:112, valor:l => l.tipo, celula:l => esc(l.tipo)},
    arquivoData(suas ? 'Entregue em' : 'Enviado em', 'Sem data'),
    arquivoNumero('tamanho', 'Tamanho', 104, linhas, l => l.tamanho, arquivoTamanho),
    {id:'situacao', nome:'Situação', largura:112, valor:situacao, celula:l => `<span class="tag ${e.baixados?.[l.id] ? 'ok' : ''}">${situacao(l)}</span>`}
  ], linhas, vazio('Nada com esses filtros', 'Apague algum filtro para ver os arquivos.')).html;
}
const arquivoModulos = c => `<div class="arquivo-modulos">${c.modulos.map((m, n) => `<div id="arquivo-m-${n}"><h3>${esc(m.nome)}</h3>${m.itens.length ? `<ul>${m.itens.map(i => `<li>${esc(i)}</li>`).join('')}</ul>` : '<p class="sub">Sem itens</p>'}</div>`).join('')}</div>`;

function arquivoCurso(c, e){
  const conteudo = {atividades:arquivoAtividades, arquivos:arquivoArquivos, entregues:(c, e) => arquivoArquivos(c, e, 'entregues'), modulos:arquivoModulos}[e.aba], nome = ARQUIVO_ABAS[e.aba], fechada = c.fechado.includes(e.aba);
  const aba = (id, texto) => `<button id="arquivo-aba-${id}" data-acao="aba" data-id="${id}" aria-pressed="${e.aba === id}">${texto} ${c.fechado.includes(id) && !c[id].length ? '' : `<span class="sub">${c[id].length}</span>`}</button>`;
  const nada = fechada ? vazio(`O Canvas não abre mais ${e.aba === 'atividades' ? 'as' : 'os'} ${nome} deste curso`, 'O professor escondeu a aba ou o acesso acabou.')
    : vazio(`Este curso não tem ${nome}`, '');
  return `${e.aviso ? bloco(e.aviso) : ''}<section class="caixa"><div class="topo arquivo-topo"><div><h2>${esc(c.nome)}</h2><span class="sub">${[c.semestre || 'Sem semestre', c.media == null ? 'sem média no Canvas' : `média ${arquivoMedia(c.media)} no Canvas`].map(esc).join(', ')}</span></div>
      <span class="seg arquivo-abas" role="group" aria-label="Parte do curso">${aba('atividades', 'Atividades')}${c.entregues.length ? aba('entregues', 'Minhas entregas') : ''}${aba('arquivos', 'Arquivos')}${aba('modulos', 'Módulos')}</span></div>
    ${fechada && c[e.aba].length ? '<p class="sub arquivo-nota">A aba Arquivos está fechada. Estes são os que aparecem nos módulos.</p>' : ''}${c[e.aba].length ? conteudo(c, e) : nada}</section>`;
}

/* busca geral: cada curso, suas atividades, entregas, arquivos e módulos */
const arquivoBuscar = d => d.cursos.flatMap(c => {
  const onde = [c.nome, c.semestre].filter(Boolean).join(', ');
  const item = (aba, tipo) => l => ({titulo:l.nome, detalhe:`${tipo}, ${onde}`, texto:l.atividade, quando:l.quando, item:{curso:c.id, aba, id:l.id, nome:l.nome}});
  return [{titulo:c.nome, detalhe:['Curso anterior', c.semestre].filter(Boolean).join(', '), item:{curso:c.id}},
    ...c.atividades.map(item('atividades', 'Atividade')), ...c.entregues.map(item('entregues', 'Minha entrega')), ...c.arquivos.map(item('arquivos', 'Arquivo')),
    ...c.modulos.map((m, n) => ({titulo:m.nome, detalhe:`Módulo, ${onde}`, texto:m.itens.join('\n'), item:{curso:c.id, aba:'modulos', modulo:n}}))];
});
function arquivoAbrirItem({curso, aba, id, nome, modulo}, e, d){
  const c = d.cursos.find(x => x.id === curso);
  if (!c || id && !c[aba].some(l => l.id === id)) return;
  Object.assign(e, {aberto:c.id, aba:aba ?? (!c.atividades.length && c.arquivos.length ? 'arquivos' : 'atividades'), aviso:null, rolagem:0});
  for (const n of ['atividades', 'entregues', 'arquivos']) delete TAB[`arquivo-${n}`];
  if (id) TAB[`arquivo-${aba}`] = {filtros:{nome:{marcados:[nome], texto:''}}, ordem:null};      /* só a linha procurada; a ficha do filtro mostra como voltar */
  if (typeof ARQUIVOS !== 'undefined') e.baixados = ARQUIVOS;
  return aba === 'arquivos' || aba === 'entregues' ? `#arquivo-f-${id}` : modulo != null ? `#arquivo-m-${modulo}` : id ? 'table.dados tbody td' : undefined;
}

registrarTela({
  buscar:arquivoBuscar, abrirItem:arquivoAbrirItem,
  id:'arquivo', nome:'Cursos anteriores', grupo:'Curso', ordem:60, modulo:'arquivo',
  icone:'<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9M10 13h4"/>',
  estado:ARQUIVO_ESTADO,
  desenhar(d, e){
    const c = d.cursos.find(x => x.id === e.aberto);
    if (c) return ['<button class="btn" id="arquivo-voltar" data-acao="voltar">Todos os cursos</button>', arquivoCurso(c, e)];
    return ['', d.cursos.length ? arquivoLista(d, e) : vazio('Nenhum curso concluído no Canvas', 'Quando um semestre terminar, as disciplinas dele aparecem aqui.')];
  },
  acoes:{
    abrir(el, e, d){
      const c = d.cursos.find(x => x.id === +el.dataset.id);
      Object.assign(e, {aberto:c.id, aba: !c.atividades.length && c.arquivos.length ? 'arquivos' : 'atividades', aviso:null, rolagem:scrollY});
      for (const n of ['atividades', 'entregues', 'arquivos']) delete TAB[`arquivo-${n}`];        /* filtro de um curso não vale para outro */
      arquivoLerBaixados().then(arquivoRedesenhar);
      requestAnimationFrame(() => { scrollTo(0, 0); document.getElementById('arquivo-voltar')?.focus({preventScroll:true}); });
    },
    voltar(el, e){
      const id = e.aberto;
      Object.assign(e, {aberto:null, aviso:null});
      requestAnimationFrame(() => { scrollTo(0, e.rolagem); document.getElementById(`arquivo-c-${id}`)?.focus({preventScroll:true}); });
    },
    aba(el, e){ e.aba = el.dataset.id; },
    baixar(el){ arquivoBaixar([+el.dataset.id]); },
    todos(el, e, d){ arquivoBaixar(arquivoPendentes(d.cursos.find(c => c.id === e.aberto)[e.aba], e.baixados).ids); },
    /* na lista o app ainda não perguntou o que já está guardado */
    async entregas(el, e, d){
      await arquivoLerBaixados();
      const { ids } = arquivoPendentes(arquivoEntregues(d), e.baixados);
      if (!ids.length) e.aviso = {tipo:'ok', t:'Suas entregas já estão guardadas.', s:'Não havia nada novo para baixar.'};
      arquivoBaixar(ids);
      arquivoRedesenhar();
    }
  }
});
if (typeof module !== 'undefined') module.exports = { ARQUIVO_ESTADO, arquivoBaixar, arquivoTamanho, arquivoPendentes, arquivoTotais, arquivoBlocos, arquivoRotulo, arquivoRecusa, arquivoFechados, arquivoNumero, arquivoData };
