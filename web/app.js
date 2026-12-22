/* Telas. As regras de matrícula ficam em regras.js e o filtro das tabelas em tabela.js. */
const ICONE = {
  grade:'<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M9 9v12M15 9v12M8 2v4M16 2v4"/>',
  curso:'<path d="M22 9 12 4 2 9l10 5 10-5Z"/><path d="M6 11v5c3 3 9 3 12 0v-5"/>',
  turmas:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  optativas:'<circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/>',
  pedido:'<path d="M9 11l3 3 8-8"/><path d="M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h9"/>',
  dados:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>',
  ok:'<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
  erro:'<path d="M12 3 2 20h20L12 3Z"/><path d="M12 10v4M12 17h.01"/>',
  aviso:'<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/>',
  pin:'<path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11Z"/><circle cx="12" cy="10" r="2.5"/>',
  busca:'<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
  tema:'<circle cx="12" cy="12" r="9"/><path d="M12 3v18a9 9 0 0 0 0-18Z" fill="currentColor"/>',
  x:'<path d="M6 6l12 12M18 6 6 18"/>',
  baixo:'<path d="m6 9 6 6 6-6"/>', esq:'<path d="m15 6-6 6 6 6"/>', dir:'<path d="m9 6 6 6-6 6"/>',
  sobe:'<path d="M12 19V5M6 11l6-6 6 6"/>', desce:'<path d="M12 5v14M6 13l6 6 6-6"/>'
};
const ic = n => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONE[n]}</svg>`;
const NOMES = {grade:'Minha grade', pedido:'O que pedir', curso:'Meu curso', turmas:'Turmas', optativas:'Optativas', dados:'Dados'};
const GRUPOS = [['Dia a dia',[]], ['Matrícula',['grade','pedido']], ['Curso',['curso','turmas','optativas']], ['App',['dados']]];
for (const t of [...TELAS].sort((a, b) => a.ordem - b.ordem || a.id.localeCompare(b.id))) {
  NOMES[t.id] = t.nome; ICONE[t.id] = t.icone;
  GRUPOS.find(g => g[0] === t.grupo)[1].push(t.id);
}
const FONTES = {perfil:['Curso, campus e turno','SGA, cabeçalho'], curriculo:['Currículo e notas','SGA, Definição Curricular'], sga_turmas:['Turmas do seu curso','SGA, plano de estudos'],
  grade_coreu:['Coração Eucarístico','Canvas, grade em PDF'], humanidades:['Filosofia e Cultura Religiosa','Canvas, planilha'], optativas:['Carga das optativas','Canvas, oferta da PUC Virtual'], calendario:['Calendário acadêmico','Canvas, PDF oficial'], matricula:['Etapas da matrícula','Canvas, página da coordenação'], limite:['Limite de horas','SGA, plano de estudos'], aluno:['Nome e foto','Canvas, seu perfil']};
const TURNOS = {MANHA:'manhã', TARDE:'tarde', NOITE:'noite', INTEGRAL:'integral'};
const ROTULOS = {sga:['SGA','Usuário','currículo, turmas e faltas'], canvas:['Canvas','E-mail da PUC','notas, avisos, materiais e grades']};
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const campus = c => c === 'Coração Eucarístico' ? 'Cor. Eucarístico' : c;

/* estado salvo no navegador; plano nulo = usar a sugestão */
const CHAVE = 'puc-matricula-v1';
const padrao = () => ({plano:null, sem:1, disp:null, desde17:undefined, opts:[], pedidos:{}, tema:null});
let S; try { S = {...padrao(), ...JSON.parse(localStorage.getItem(CHAVE) || '{}')}; } catch { S = padrao(); }
const salvar = () => { try { localStorage.setItem(CHAVE, JSON.stringify(S)); } catch {} };

let D = null, R = null, STATUS = {fontes:{}, rodando:false};
let ARQUIVOS = {};                                             /* baixados do Canvas: {id: {nome, tamanho}} */
let CONTAS = null, rascunho = {}, aviso = null, aberta = null, anterior = null, menu = null, soMeus = true, ALT = null, MENUS = {};
const TAB = {};
const zerarTabelas = () => { for (const k in TAB) delete TAB[k]; Object.assign(TAB, {turmas:{filtros:{}, ordem:null}, optativas:{filtros:{}, ordem:null}, historico:{filtros:{}, ordem:{col:'sem', dir:-1}}}); };
zerarTabelas();

const MAT = id => R.MAT[id] ?? {curto:id.slice(4), nome:id.slice(4), sigla:'Opt', cor:'stone'};   /* "opt:Nome" = optativa presencial */
const tom = id => `style="--c:var(--${esc(MAT(id).cor)})"`;
const SEM = n => D.datas.semestres[n - 1];
const doSem = sem => R.doSem(S, sem);
const prazo = () => !D.datas.plano_fim ? null : Math.max(0, Math.floor((new Date(D.datas.plano_fim + 'T23:59') - new Date()) / 864e5));
const curta = iso => !iso ? 'data não publicada' : iso.split('-').reverse().join('/');
const casa = () => campus(R.campusBase);

/* ---------- semana ---------- */
const perto = (h, horas) => horas.reduce((a, b) => Math.abs(R.minutos(b) - R.minutos(h)) < Math.abs(R.minutos(a) - R.minutos(h)) ? b : a);
const BLOCOS_DE_AULA = [['07:00','07:50'],['08:50','09:40'],['10:40','11:30','12:20'],['13:30','14:20'],['15:20','16:10'],['17:10','18:00'],['19:00','19:50'],['20:50','21:40']];
const inicioDoBloco = h => BLOCOS_DE_AULA.find(b => b.includes(perto(h, R.AULAS)))[0];

function semana(lista){
  const sab = lista.some(t => t.slots.some(s => s[0] === 'sab'));
  const dias = R.DIAS.slice(0, sab ? 6 : 5);
  /* linhas: os horários que o aluno aceita e os das turmas mostradas; 12:20 só quando há aula */
  const usadas = lista.flatMap(t => t.slots.map(s => perto(s[1], R.AULAS)));
  const horas = R.AULAS.filter(h => (R.permite(h, S) && h !== '12:20') || usadas.includes(h));
  const LINHA = {}, alturas = ['34px'];
  let intervalo = 0;
  horas.forEach(h => {
    if (h === '20:50' && LINHA['19:50']) { intervalo = alturas.length + 1; alturas.push('14px'); }
    LINHA[h] = alturas.length + 1; alturas.push('46px');
  });
  let h = `<div class="semana" style="--dias:${dias.length};grid-template-rows:${alturas.join(' ')}"><div style="grid-row:1;grid-column:1;border-bottom:1px solid var(--line)"></div>`;
  dias.forEach(([,n],i) => {
    h += `<div class="cab" style="grid-column:${i+2}">${n}</div>`;
    Object.values(LINHA).forEach(r => h += `<div class="cel" style="grid-column:${i+2};grid-row:${r}"></div>`);
  });
  Object.entries(LINHA).forEach(([hr,r]) => h += `<div class="hora" style="grid-row:${r}">${hr}</div>`);
  if (intervalo) h += `<div class="intervalo" style="grid-row:${intervalo}"></div>`;
  dias.forEach(([d],i) => {
    const itens = [];
    lista.forEach(t => t.slots.filter(s => s[0] === d).map(s => LINHA[perto(s[1], horas)]).sort((a,b) => a-b)
      .forEach(r => { const u = itens.at(-1); if (u && u.t === t && u.fim === r) u.fim = r+1; else itens.push({t, ini:r, fim:r+1}); }));
    itens.forEach(x => {
      const juntos = itens.filter(y => y.ini < x.fim && x.ini < y.fim);
      const ruim = lista.some(o => o !== x.t && R.problema(x.t,o) && o.slots.some(s => s[0] === d));
      const larg = juntos.length > 1 ? `width:calc(${100/juntos.length}% - 4px);margin-left:calc(${100/juntos.length*juntos.indexOf(x)}% + 2px);` : '';
      const m = MAT(x.t.m);
      h += `<button class="ev ${x.t.etapa === 2 ? 'vaga' : ''} ${ruim ? 'ruim' : ''}" data-abrir="${esc(x.t.m)}" title="${esc(m.nome)}, turma ${esc(x.t.turma)}" style="--c:var(--${esc(m.cor)});grid-column:${i+2};grid-row:${x.ini}/${x.fim};${larg}"><b class="longa">${esc(m.curto)}</b><b class="curta">${esc(m.sigla)}</b><span>${x.t.campus ? esc(campus(x.t.campus)) : ''}</span></button>`;
    });
  });
  return h + '</div>';
}
const legenda = () => `<div class="rodape"><span><i style="background:var(--muted);border-left:3px solid var(--fg2)"></i>Pode pedir agora (1ª etapa)</span><span><i style="border:1px dashed var(--fg2)"></i>Só na alteração, se sobrar vaga</span><span><i style="border:1.5px solid var(--bad)"></i>Choque</span></div>`;

/* ---------- peças ---------- */
const etapaNome = t => t.etapa === 1 ? '1ª etapa' : 'Alteração';
const etapaTag = t => `<span class="tag ${t.etapa === 1 ? 'ok' : 'warn'}">${etapaNome(t)}</span>`;
const campusTag = c => `<span class="tag">${ic('pin')}${esc(campus(c))}</span>`;
const barra = (v, max) => `<div class="barra-p ${v > max ? 'bad' : ''}"><i style="width:${max ? Math.min(100, v/max*100) : 0}%"></i></div>`;
const bloco = v => `<div class="situacao" style="--k:var(--${{ok:'ok',erro:'bad',aviso:'warn'}[v.tipo]})" role="status">${ic(v.tipo)}<div><b>${esc(v.t)}</b><p class="sub">${esc(v.s)}</p></div></div>`;
const vazio = (t, s) => `<div class="vazio"><b>${t}</b>${s}</div>`;
const pendencia = () => D.optativasPendentes.length ? bloco({tipo:'aviso', t:`${D.optativasPendentes.reduce((s,o) => s + o.horas, 0)}h de optativas ainda não estão creditadas.`, s:`${D.optativasPendentes.map(o => o.nome).join(' e ')} ${D.optativasPendentes.length > 1 ? 'aparecem' : 'aparece'} como extracurricular no SGA. Peça o aproveitamento ao colegiado.`}) : '';
const quando = () => `<span class="seg" role="group" aria-label="Quando posso ter aula">${R.BLOCOS.map(([k,n]) => `<button data-disp="${k}" aria-pressed="${S.disp.includes(k)}">${n}</button>`).join('')}</span>${S.disp.includes('tarde') ? `<button class="btn escolha" data-menu="tarde" aria-expanded="${menu === 'tarde'}">Tarde a partir de ${S.desde17 ? '17:10' : '13:30'}${ic('baixo')}</button>` : ''}`;
const horarioOpt = o => { const t = o.turmas.filter(x => x.slots.length); return t.length ? t.map(x => R.horario(x)).join(' ou ') : 'Sem horário fixo'; };
const cargaTexto = o => o.horas ? `${o.horas}h` : 'Não informada';
const iniciais = nome => nome.split(/\s+/).filter(Boolean).filter((_,i,a) => i === 0 || i === a.length - 1).map(p => p[0]).join('').toUpperCase();
const nomeProprio = nome => (nome === nome.toUpperCase() ? nome.toLowerCase().replace(/(^|\s)(\p{L})/gu, (_, e, l) => e + l.toUpperCase()).replace(/\s(Da|De|Do|Das|Dos|E)(?=\s)/g, m => m.toLowerCase()) : nome).trim();
const nomeCurto = nome => { const p = nomeProprio(nome).split(/\s+/); return p.length > 1 ? `${p[0]} ${p.at(-1)}` : p[0]; };
const avatar = (classe = '') => D.aluno.foto ? `<img class="avatar ${classe}" src="${esc(D.aluno.foto)}" alt="">` : `<i class="avatar ${classe}">${esc(iniciais(D.aluno.nome))}</i>`;

/* ---------- tabelas com um campo por coluna ---------- */
function tabela(nome, colunas, linhas, semNada){
  const est = TAB[nome] ??= {filtros:{}, ordem:null}, r = Tabela.aplicar(colunas, linhas, est);
  const marcas = colunas.flatMap(c => { const f = est.filtros[c.id]; return [...(f?.marcados ?? []).map(v => [c, v]), ...(f?.texto ? [[c, null]] : [])]; });
  const cabecalho = colunas.map(c => {
    if (c.fixa) return `<th><span class="so-leitor">${c.nome}</span></th>`;
    const id = `${nome}:${c.id}`, f = est.filtros[c.id], ordem = est.ordem?.col === c.id ? est.ordem.dir : 0, n = f?.marcados?.length;
    MENUS[id] = () => {
      const opcoes = Tabela.opcoes(colunas, c.id, linhas, est).filter(([v]) => !f?.texto || Tabela.norm(v).includes(Tabela.norm(f.texto)) || f.marcados?.includes(v));
      const visiveis = opcoes.filter(([v], i) => i < 200 || f?.marcados?.includes(v)), resto = opcoes.length - visiveis.length;      /* milhares de caixas travariam a digitação */
      return `<div class="menu-ordem"><button data-ordenar="${id}:1" aria-pressed="${ordem === 1}">${ic('sobe')}Crescente</button><button data-ordenar="${id}:-1" aria-pressed="${ordem === -1}">${ic('desce')}Decrescente</button></div>
      <ul class="menu-lista">${visiveis.map(([v, q], i) => `<li><label><input type="checkbox" data-marcar="${id}" id="m-${i}" value="${esc(v)}" ${f?.marcados?.includes(v) ? 'checked' : ''}><span>${esc(v)}</span><small>${q}</small></label></li>`).join('') || '<li class="menu-vazio">Nenhum valor com esse texto</li>'}${resto ? `<li class="menu-vazio">E mais ${resto}. Digite para achar.</li>` : ''}</ul>
      ${f ? `<button class="menu-limpar" data-limpar="${id}">Limpar esta coluna</button>` : ''}`;
    };
    return `<th aria-sort="${ordem === 1 ? 'ascending' : ordem === -1 ? 'descending' : 'none'}"><span class="col ${f || ordem ? 'ativo' : ''}" style="min-width:${c.largura ?? 112}px"><input id="c-${nome}-${c.id}" data-busca="${id}" value="${esc(f?.texto ?? '')}" placeholder="${c.nome}${n ? ` (${n})` : ''}" aria-label="Filtrar por ${c.nome}" autocomplete="off"><button data-menu="${id}" aria-label="Opções de ${c.nome}" aria-expanded="${menu === id}">${ic(ordem === 1 ? 'sobe' : ordem === -1 ? 'desce' : 'baixo')}</button></span></th>`;
  }).join('');
  const fichas = marcas.length ? `<div class="fichas">${marcas.map(([c, v]) => `<button data-ficha="${nome}:${c.id}" ${v === null ? '' : `data-valor="${esc(v)}"`} aria-label="Remover filtro">${c.nome}: ${esc(v === null ? `“${est.filtros[c.id].texto}”` : v)}${ic('x')}</button>`).join('')}<button class="limpar" data-limpar="${nome}">Limpar tudo</button></div>` : '';
  return {total: r.length, html: `${fichas}<div class="rolagem"><table class="dados"><thead><tr>${cabecalho}</tr></thead><tbody>${r.map(l => `<tr class="${l.classe ?? ''}">${colunas.map(c => `<td class="${c.classe ?? ''}">${c.celula(l)}</td>`).join('')}</tr>`).join('') || `<tr><td colspan="${colunas.length}">${semNada}</td></tr>`}</tbody></table></div>`};
}

/* ---------- grades alternativas ---------- */
function alternativas(){
  const chave = [...S.disp].sort().join() + S.desde17;
  if (ALT?.chave !== chave) {
    const um = R.longe ? [] : R.resolver(D.materias.map(m => m.id), S);
    const lista = um.length ? um.map(g => [g]) : R.divisoes(S);
    ALT = {chave, modo: um.length ? 1 : 2, lista, planos: lista.map(x => R.planoDe(x))};
  }
  return ALT;
}
const mesmoPlano = (a, b) => D.materias.every(m => a[m.id]?.key === b[m.id]?.key && a[m.id]?.sem === b[m.id]?.sem);
function seletorDeGrades(){
  const a = alternativas(), n = a.lista.length;
  if (!n || !D.materias.length) return '';
  const i = a.planos.findIndex(p => mesmoPlano(S.plano, p));
  const oQue = a.modo === 2 ? `formas de dividir as matérias entre ${SEM(1)} e ${SEM(2)}` : R.cabeEmUm ? `grades com todas as matérias em ${SEM(1)}` : 'grades com todas as matérias; as optativas ficam para depois';
  let detalhe = 'A grade atual foi montada por você. As setas mostram as automáticas.';
  if (i >= 0) {
    const g = a.lista[i].flat(), fora = g.filter(t => t.campus !== R.campusBase).length, vaga = g.filter(t => t.etapa === 2).length;
    detalhe = [fora ? `${fora} fora de ${casa()}` : `Tudo em ${casa()}`, vaga ? `${vaga} ${vaga > 1 ? 'dependem' : 'depende'} de vaga` : 'tudo na 1ª etapa'].join(', ') + '.';
  }
  return `<div class="alternativas"><div class="passo"><button data-alt="-1" id="alt-ant" aria-label="Grade anterior">${ic('esq')}</button><b>${i >= 0 ? `${i + 1} de ${n}` : n}</b><button data-alt="1" id="alt-prox" aria-label="Próxima grade">${ic('dir')}</button></div><div><span>${oQue}</span><span class="sub">${esc(detalhe)}</span></div></div>`;
}

/* ---------- contas ---------- */
const campo = (nome, rotulo, tipo, dica) => `<label class="campo"><span>${rotulo}</span><input type="${tipo}" id="${nome}" data-conta="${nome}" value="${esc(rascunho[nome] ?? (tipo === 'password' ? '' : dica))}" ${tipo === 'password' ? `placeholder="${dica}" autocomplete="off"` : 'autocomplete="username"'} ${STATUS.rodando ? 'disabled' : ''}></label>`;
function formContas(){
  if (!CONTAS) return '';
  const partes = Object.entries(ROTULOS).map(([k, [nome, usuario, serve]]) => `<fieldset><legend>${nome}<small>${serve}</small></legend>${campo(`${k}_usuario`, usuario, 'text', CONTAS[k].usuario)}${campo(`${k}_senha`, 'Senha', 'password', CONTAS[k].senha_salva ? 'Salva. Digite só para trocar' : '')}${k === 'canvas' ? `<button type="button" class="btn" data-conectar ${STATUS.rodando ? 'disabled' : ''}>Conectar Canvas</button><small>${STATUS.janela ? 'Depois, abra a janela do Canvas pelo botão que aparece aqui em cima' : 'Abre uma janela'} para a confirmação em duas etapas. Responda “Sim” para continuar conectado.</small>` : ''}</fieldset>`).join('');
  return `<form class="caixa" data-contas><div class="topo"><h2>Acesso</h2><span class="sub">Fica só neste computador, no arquivo .env</span></div><div class="contas">${partes}</div><div class="rodape"><button class="btn cheio" ${STATUS.rodando ? 'disabled' : ''}>Salvar e atualizar</button></div></form>`;
}

/* ---------- meu curso ---------- */
const media = l => { const c = l.filter(x => x.nota != null && x.horas); const h = c.reduce((s,x) => s + x.horas, 0); return h ? Math.round(c.reduce((s,x) => s + x.nota * x.horas, 0) / h) : null; };
function grafico(semestres){
  if (!semestres.length) return vazio('Sem notas ainda', 'As médias aparecem quando houver disciplinas concluídas.');
  const notas = semestres.map(s => s.media), destaque = i => i === notas.length - 1 || notas[i] === Math.max(...notas) || notas[i] === Math.min(...notas);
  return `<div class="grafico" role="group" aria-label="Média das notas por semestre"><div class="plano"><i class="guia" style="bottom:100%"><span>100</span></i><i class="guia" style="bottom:60%"><span>60</span></i>
    ${semestres.map((s,i) => `<div class="coluna" tabindex="0" id="g-${i}" data-dica="${s.sem}: média ${s.media} em ${s.n} ${s.n > 1 ? 'disciplinas' : 'disciplina'}" aria-label="${s.sem}: média ${s.media}"><i style="height:${s.media}%">${destaque(i) ? `<b>${s.media}</b>` : ''}</i><small><em>${s.sem.slice(0,2)}</em>${s.sem.slice(2)}</small></div>`).join('')}</div></div>`;
}

/* ---------- telas: cada uma devolve [ações do topo, corpo] ---------- */
const telas = {
  grade(){
    const h = R.horas(S, S.sem), dep = doSem(S.sem).filter(t => t.etapa === 2).length;
    const faltam = D.materias.filter(m => R.PORKEY[S.plano[m.id]?.key]).length;
    const eletivas = R.optativasNaGrade(S, S.sem);
    const semHora = [...doSem(S.sem).filter(t => !t.slots.length).map(t => [MAT(t.m).curto, MAT(t.m).cor]),
      ...R.optativasDe(S, S.sem).filter(n => !eletivas.some(o => o.nome === n)).map(n => [n, 'stone'])];
    const falta = R.faltamOptativas(S);
    return [
      `<div class="seg">${[1,2].map(n => `<button data-sem="${n}" aria-pressed="${S.sem === n}">${SEM(n)}</button>`).join('')}</div>${quando()}<button class="btn" data-sugerir>Sugerir grade</button>`,
      `${bloco(R.veredito(S))}${pendencia()}
      <div class="numeros">
        <div><span class="sub">Carga em ${SEM(S.sem)}</span><strong>${h}h <small>de ${D.limiteHoras}h</small></strong>${barra(h, D.limiteHoras)}</div>
        <div><span class="sub">Optativas escolhidas</span><strong>${R.escolhidas(S)}h <small>de ${R.horasOptativas}h que faltam</small></strong>${barra(Math.min(R.escolhidas(S), R.horasOptativas), R.horasOptativas)}<a class="sub" href="#optativas">${falta ? `faltam ${falta}h` : 'completo'}</a></div>
        <div><span class="sub">Dependem de vaga</span><strong>${dep} <small>${dep === 1 ? 'turma' : 'turmas'}</small></strong><span class="sub">na alteração, ${D.datas.alteracao_inicio ? `a partir de ${esc(D.datas.alteracao_inicio)}` : 'data não publicada'}</span></div>
        <div><span class="sub">1ª etapa fecha em</span><strong>${prazo() ?? 'sem data'} <small>${prazo() === null ? '' : 'dias'}</small></strong><a class="sub" href="#pedido">${curta(D.datas.plano_fim)}, ver o que pedir</a></div>
      </div>
      ${seletorDeGrades()}
      <div class="duas">
        <section class="caixa" aria-label="Semana">${semana([...doSem(S.sem), ...eletivas.map(o => ({...o.turma, campus:'', etapa:1}))])}
          ${semHora.length ? `<div class="soltas"><span class="sub">Sem horário fixo</span>${semHora.map(([n, cor]) => `<span class="solta" style="--c:var(--${esc(cor)})">${esc(n)}</span>`).join('')}</div>` : ''}${legenda()}${S.sem === 2 ? `<p class="rodape">A oferta de ${SEM(2)} não saiu. Os horários são os de ${SEM(1)}.</p>` : ''}</section>
        <div class="lado">
          <section class="caixa"><div class="topo"><h2>Matérias</h2><span class="sub">${faltam} de ${D.materias.length}</span></div><ul class="lista">
          ${D.materias.map(m => { const p = S.plano[m.id], t = p && R.PORKEY[p.key]; return `<li><button class="item" data-abrir="${esc(m.id)}"><i class="cor ${t ? '' : 'oca'}" ${tom(m.id)}></i><span><b>${esc(m.curto)}</b><span class="sub">${t ? R.horario(t) + (p.sem !== S.sem ? `, em ${SEM(p.sem)}` : '') : 'Fora da grade'}</span></span><span class="sub">${m.horas}h</span></button></li>`; }).join('') || `<li>${vazio('Nenhuma obrigatória a cursar', '')}</li>`}
          </ul></section>
          <section class="caixa"><div class="topo"><h2>Optativas</h2><span class="sub">${R.escolhidas(S)}h</span></div><ul class="lista">
          ${S.opts.map(n => { const o = R.eletiva(n), depois = !R.optativasDe(S, S.sem).includes(n); return `<li class="item fixo"><i class="cor" style="--c:var(--stone)"></i><span><b title="${esc(n)}">${esc(n)}</b><span class="sub">${o ? horarioOpt(o) : ''}${depois ? `, em ${SEM(S.sem === 1 ? 2 : 1)}` : ''}${o && !o.horas ? `. Carga não publicada, contando ${R.cargaDe(n)}h` : ''}</span></span><span class="sub">${R.cargaDe(n)}h</span><button class="tirar" data-opttirar="${esc(n)}" aria-label="Tirar ${esc(n)}">${ic('x')}</button></li>`; }).join('')}
          <li><a class="mais" href="#optativas">${falta ? `Escolher optativas, faltam ${falta}h` : 'Ver optativas'}</a></li></ul></section>
        </div>
      </div>`];
  },
  curso(){
    const o = D.optativasHoras, acg = D.horasComplementares;
    const feitas = D.cursadas.filter(c => c.sem !== 'Em curso'), emCurso = D.cursadas.filter(c => c.sem === 'Em curso');
    const porSem = Object.entries(feitas.reduce((r,c) => ((r[c.sem] ??= []).push(c), r), {})).sort().map(([sem, l]) => ({sem, n: l.length, media: media(l)})).filter(s => s.media != null);
    const feitasH = D.horasAluno || feitas.reduce((s,c) => s + c.horas, 0), emCursoH = emCurso.reduce((s,c) => s + c.horas, 0);
    const pct = D.horasCurso ? Math.min(100, Math.round(feitasH / D.horasCurso * 100)) : 0;
    const v = R.veredito(S), previsao = v.tipo === 'ok' ? (D.datas.formatura.find(f => v.t.includes(f)) ?? '') : '';
    const periodos = Object.entries(D.materias.reduce((r,m) => ((r[m.periodo] ??= []).push(m), r), {})).sort((a,b) => a[0] - b[0]);
    const hist = tabela('historico', [
      {id:'sem', nome:'Semestre', valor:c => c.sem, celula:c => esc(c.sem), largura:120},
      {id:'nome', nome:'Disciplina', valor:c => c.nome, celula:c => esc(c.nome), largura:260},
      {id:'horas', nome:'Carga', valor:c => `${c.horas}h`, celula:c => `${c.horas}h`, classe:'num', largura:90},
      {id:'nota', nome:'Nota', valor:c => c.nota == null ? 'Sem nota' : String(c.nota), celula:c => c.nota == null ? '<span class="tag">Sem nota</span>' : c.nota, classe:'num', largura:90}
    ], [...D.cursadas], vazio('Nada com esses filtros', 'Apague algum filtro para ver o histórico.'));
    const perfil = [D.perfil.campus && `Campus ${D.perfil.campus}`, TURNOS[D.perfil.turno]].filter(Boolean).join(', ');
    return [`<span class="tag">Currículo ${esc(D.curriculo)}</span>`,
    `<section class="caixa perfil">
      <div class="quem">${D.aluno ? avatar('grande') : ''}<div>${D.aluno ? `<h2>${esc(nomeProprio(D.aluno.nome))}</h2>` : ''}<p>${esc(D.perfil.curso)}</p><p class="sub">${esc(perfil)}</p></div></div>
      <div class="progresso"><div class="grande-num"><strong>${pct}%</strong><span class="sub">${feitasH}h de ${D.horasCurso}h cumpridas${D.horasAluno ? ', segundo o SGA' : ''}</span></div>
        <div class="trilho"><i class="feito" style="width:${pct}%"></i><i class="curso" style="width:${D.horasCurso ? Math.min(100 - pct, emCursoH / D.horasCurso * 100) : 0}%"></i></div>
        <p class="legendinha"><span><i class="feito"></i>Cumpridas</span><span><i class="curso"></i>Em curso, ${emCursoH}h</span><span><i></i>Restante</span></p></div>
    </section>
    ${pendencia()}
    <div class="numeros">
      <div><span class="sub">Média das notas</span><strong>${media(feitas) ?? 'sem notas'}</strong><span class="sub">ponderada pela carga, calculada pelo app</span></div>
      <div><span class="sub">Disciplinas concluídas</span><strong>${feitas.length}</strong><span class="sub">em ${new Set(feitas.map(c => c.sem)).size} semestres</span></div>
      <div><span class="sub">Atividades complementares</span><strong>${acg.feitas}h <small>de ${acg.exigidas}h</small></strong>${barra(acg.feitas, acg.exigidas)}<span class="sub">${acg.feitas < acg.exigidas ? 'registre pelo SGA' : 'completo'}</span></div>
      <div><span class="sub">Formatura com a grade atual</span><strong>${previsao ? previsao.replace(' de ', '/') : 'sem previsão'}</strong><a class="sub" href="#grade">ver a grade</a></div>
    </div>
    <section class="caixa"><div class="topo"><h2>Média por semestre</h2><span class="sub">de 0 a 100, o mínimo para passar é 60</span></div>${grafico(porSem)}</section>
    <section class="caixa"><div class="topo"><h2>O que falta, por período</h2><span class="sub">${D.materias.length} matérias e ${o.total - o.feitas}h de optativas</span></div>
      <div class="periodos">${periodos.map(([p, l]) => `<div><h3>${p}º período</h3><ul>${l.map(m => { const posta = S.plano[m.id] && R.PORKEY[S.plano[m.id].key]; return `<li><i class="cor" ${tom(m.id)}></i><span><b>${esc(m.nome)}</b><span class="sub">${m.horas}h, ${posta ? `${R.horario(posta)} em ${SEM(S.plano[m.id].sem)}` : 'fora da grade'}</span></span></li>`; }).join('')}</ul></div>`).join('')}
        <div><h3>Optativas</h3><p><b>${o.feitas}h</b> feitas de ${o.total}h</p>${barra(o.feitas, o.total)}<p class="sub">${R.escolhidas(S) ? `${R.escolhidas(S)}h escolhidas para cursar.` : 'Nenhuma escolhida ainda.'} <a href="#optativas">Escolher</a></p></div></div></section>
    <section class="caixa"><div class="topo"><h2>Histórico</h2><span class="sub">${hist.total} de ${D.cursadas.length}</span></div>${hist.html}</section>`];
  },
  turmas(){
    const situacao = t => {
      const p = S.plano[t.m];
      if (p?.key === t.key) return ['Na grade', `Na grade de ${SEM(p.sem)}`, 'ok'];
      if (!R.podeEscolher(t, S)) return ['Fora do horário', 'Fora do seu horário', ''];
      const bate = R.doSem(S, S.sem, t.m).find(o => R.problema(t, o));
      return bate ? ['Com choque', `${R.problema(t, bate) === 'choque' ? 'Choca com' : 'Longe de'} ${MAT(bate.m).curto}`, 'bad'] : ['Livre', 'Livre', ''];
    };
    const linhas = R.turmas.filter(t => !soMeus || R.podeEscolher(t, S)).map(t => ({t, s: situacao(t), classe: S.plano[t.m]?.key === t.key ? 'marcada' : ''}));
    const dias = t => t.slots.length ? [...new Set(t.slots.map(s => R.DIAS.find(d => d[0] === s[0])[1]))] : ['Sem horário'];
    const horas = t => t.slots.length ? [...new Set(t.slots.map(s => inicioDoBloco(s[1])))].sort() : ['Sem horário'];
    const tab = tabela('turmas', [
      {id:'acao', nome:'Ação', fixa:true, celula:l => S.plano[l.t.m]?.key === l.t.key ? `<button class="btn mini" data-tirar="${esc(l.t.m)}">Tirar</button>` : `<button class="btn mini" data-por="${esc(l.t.key)}" ${R.podeEscolher(l.t, S) ? '' : 'disabled title="Fora dos horários que você marcou"'}>Pôr</button>`},
      {id:'materia', nome:'Matéria', largura:150, valor:l => MAT(l.t.m).curto, celula:l => `<span class="nome"><i class="cor" ${tom(l.t.m)}></i><span>${esc(MAT(l.t.m).curto)}${l.t.obs ? `<small>${esc(l.t.obs)}</small>` : ''}</span></span>`},
      {id:'dia', nome:'Dia', largura:80, valor:l => dias(l.t), ordem:l => R.DIAS.findIndex(d => d[0] === l.t.slots[0]?.[0]), ordemValor:v => R.DIAS.findIndex(d => d[1] === v), celula:l => dias(l.t).join(', ')},
      {id:'hora', nome:'Horário', largura:88, valor:l => horas(l.t), celula:l => horas(l.t).join(', ')},
      {id:'campus', nome:'Campus', largura:104, valor:l => campus(l.t.campus), celula:l => campusTag(l.t.campus)},
      {id:'turma', nome:'Turma', largura:84, valor:l => l.t.turma, celula:l => esc(l.t.turma)},
      {id:'curso', nome:'Curso', largura:120, valor:l => l.t.curso, celula:l => esc(l.t.curso)},
      {id:'quando', nome:'Quando pedir', largura:104, valor:l => etapaNome(l.t), celula:l => etapaTag(l.t)},
      {id:'situacao', nome:'Situação', largura:108, valor:l => l.s[0], celula:l => `<span class="estado quebra ${l.s[2]}">${esc(l.s[1])}</span>`}
    ], linhas, vazio('Nenhuma turma com esses filtros', 'Apague algum filtro ou desligue "Só nos meus horários".'));
    return [`<label class="chave"><input type="checkbox" role="switch" id="so-meus" ${soMeus ? 'checked' : ''}>Só nos meus horários</label><div class="seg">${[1,2].map(n => `<button data-sem="${n}" aria-pressed="${S.sem === n}">${SEM(n)}</button>`).join('')}</div>`,
    `<section class="caixa"><div class="topo"><h2>${tab.total} ${tab.total === 1 ? 'turma' : 'turmas'}</h2><span class="sub">Digite ou abra o campo de cada coluna para filtrar</span></div>${tab.html}</section>`];
  },
  optativas(){
    const o = D.optativasHoras, falta = R.faltamOptativas(S), escolhidas = R.escolhidas(S);
    const linhas = D.optativas.map(e => ({e, on: S.opts.includes(e.nome), classe: S.opts.includes(e.nome) ? 'marcada' : ''}));
    const tab = tabela('optativas', [
      {id:'acao', nome:'Escolher', fixa:true, celula:l => `<input type="checkbox" data-opt="${esc(l.e.nome)}" id="o-${D.optativas.indexOf(l.e)}" aria-label="Escolher ${esc(l.e.nome)}" ${l.on ? 'checked' : ''} ${!l.on && !falta ? 'disabled' : ''}>`},
      {id:'nome', nome:'Disciplina', largura:260, valor:l => l.e.nome, celula:l => esc(l.e.nome)},
      {id:'carga', nome:'Carga', largura:110, valor:l => cargaTexto(l.e), ordem:l => l.e.horas ?? 0, celula:l => l.e.horas ? `<span class="tag ${l.e.horas < 80 ? 'warn' : ''}">${l.e.horas}h</span>` : '<span class="sub">Não informada</span>'},
      {id:'turma', nome:'Turma', largura:130, valor:l => l.e.turmas.map(t => t.turma), celula:l => l.e.turmas.map(t => esc(t.turma)).join(', ')},
      {id:'horario', nome:'Horário', largura:150, valor:l => horarioOpt(l.e), celula:l => esc(horarioOpt(l.e))},
      {id:'escolha', nome:'Situação', largura:120, valor:l => l.on ? 'Escolhida' : 'Disponível', celula:l => l.on ? '<span class="estado ok">Escolhida</span>' : '<span class="sub">Disponível</span>'}
    ], linhas, vazio('Nada com esses filtros', 'Apague algum filtro.'));
    const curtas = S.opts.map(n => R.eletiva(n)).filter(e => e?.horas && e.horas < 80);
    const semCarga = S.opts.filter(n => !R.eletiva(n)?.horas);
    return [`<span class="tag ${falta ? 'warn' : 'ok'}">${escolhidas}h escolhidas</span>`,
    `<div class="numeros tres"><div><span class="sub">Já feitas</span><strong>${o.feitas}h <small>de ${o.total}h</small></strong>${barra(o.feitas, o.total)}</div>
      <div><span class="sub">Escolhidas</span><strong>${escolhidas}h <small>de ${R.horasOptativas}h</small></strong>${barra(Math.min(escolhidas, R.horasOptativas), R.horasOptativas)}</div>
      <div><span class="sub">Ainda faltam</span><strong>${falta}h</strong><span class="sub">${falta ? 'cada vaga do currículo tem 80h' : 'nada a escolher'}</span></div></div>
    ${curtas.length ? bloco({tipo:'aviso', t:'Há optativa com menos de 80h.', s:`${curtas.map(e => `${e.nome} (${e.horas}h)`).join(', ')}: não preenche uma vaga inteira. Some outra ou confirme com o colegiado.`}) : ''}${semCarga.length ? bloco({tipo:'aviso', t:'Há optativa sem carga publicada.', s:`${semCarga.join(', ')}: o app conta como uma vaga inteira. Confirme a carga antes de pedir.`}) : ''}${pendencia()}
    <section class="caixa"><div class="topo"><h2>${tab.total} ofertadas para você</h2><span class="sub">Lista da tela de matrícula, carga da oferta da PUC Virtual</span></div>${tab.html}</section>`];
  },
  pedido(){
    const l = doSem(1), eletivas = R.optativasDe(S, 1).map(n => R.eletiva(n)).filter(Boolean), presenciais = R.optativasNaGrade(S, 1);
    const turmaDe = e => presenciais.find(p => p.nome === e.nome)?.turma.turma ?? e.turmas[0]?.turma ?? '';
    const marcar = (chave, rotulo, id) => `<input type="checkbox" data-pedido="${esc(chave)}" id="${esc(id)}" ${S.pedidos[chave] ? 'checked' : ''} aria-label="Já pedi ${esc(rotulo)}">`;
    const tabelaDe = (n, titulo, sub) => {
      const linhas = l.filter(t => t.etapa === n).map(t => `<tr><td>${marcar(t.key, MAT(t.m).curto, `p-${t.m}`)}</td><td><span class="nome"><i class="cor" ${tom(t.m)}></i>${esc(MAT(t.m).nome)}</span></td><td>${esc(t.turma)}<small>${esc(t.curso)}</small></td><td>${R.horario(t)}</td><td>${campusTag(t.campus)}</td></tr>`)
        .concat(n === 1 ? eletivas.map((e,i) => `<tr><td>${marcar(`opt|${e.nome}`, e.nome, `p-o${i}`)}</td><td><span class="nome"><i class="cor" style="--c:var(--stone)"></i>${esc(e.nome)}</span></td><td>${esc(turmaDe(e))}<small>Optativa, ${e.horas ? `${e.horas}h` : 'carga não publicada'}</small></td><td>${esc(horarioOpt(e))}</td><td></td></tr>`) : []);
      return `<section class="caixa"><div class="topo"><h2>${titulo}</h2><span class="sub">${sub}</span></div>${linhas.length ? `<div class="rolagem"><table><thead><tr><th style="width:80px">Já pedi</th><th>Matéria</th><th>Turma</th><th>Horário</th><th>Campus</th></tr></thead><tbody>${linhas.join('')}</tbody></table></div>` : vazio('Nada nesta etapa', 'A grade atual não tem turmas aqui.')}</section>`;
    };
    return ['<button class="btn cheio" data-copiar>Copiar lista</button>',
    `${bloco({tipo:'aviso', t: prazo() === null ? 'A data da 1ª etapa não foi publicada.' : prazo() ? `Faltam ${prazo()} dias para a 1ª etapa.` : 'A 1ª etapa encerrou.', s:'Você confirma no SGA. O app não envia nem aceita nada por você.'})}
    ${tabelaDe(1, `1ª etapa, até ${curta(D.datas.plano_fim)}`, 'Seu curso, turno e optativas')}
    ${tabelaDe(2, D.datas.alteracao_inicio ? `Alteração, a partir de ${esc(D.datas.alteracao_inicio)}` : 'Alteração', 'Outros cursos e campi, se sobrar vaga')}
    <section class="caixa"><div class="topo"><h2>Datas</h2><span class="sub">Calendário da PUC e página de matrícula do Canvas</span></div>${D.datas.aviso ? bloco({tipo:'aviso', t:'Confirme as datas.', s:D.datas.aviso}) : ''}<ul class="tempo">${D.datas.eventos.map(([d,t],i) => `<li class="${i === 0 && prazo() ? 'agora' : ''}"><span class="sub">${esc(d)}</span><i></i><span>${esc(t)}</span></li>`).join('')}</ul></section>`];
  },
  dados(){
    const linhas = Object.entries({...FONTES, ...STATUS.modulos}).map(([k, [nome, origem]]) => {
      const f = STATUS.fontes[k];
      const situacao = !f ? '<span class="tag">Nunca atualizado</span>' : f.nao_se_aplica ? '<span class="tag">Não se aplica</span>' : f.ok ? '<span class="tag ok">Em dia</span>' : '<span class="tag bad">Erro</span>';
      return `<tr><td><b style="font-weight:500">${nome}</b><small>${origem}</small></td><td>${situacao}${f?.mensagem ? `<small>${esc(f.mensagem)}</small>` : ''}</td><td class="sub">${f?.quando ? esc(f.quando) : ''}</td></tr>`;
    }).join('');
    return [`<button class="btn" data-synccanvas ${STATUS.rodando ? 'disabled' : ''}>Só o Canvas</button><button class="btn cheio" data-sync ${STATUS.rodando ? 'disabled' : ''}>${STATUS.rodando && !['canvas','baixar'].includes(STATUS.tarefa) ? 'Atualizando…' : 'Atualizar agora'}</button>`,
    `${aviso ? bloco(aviso) : ''}${STATUS.rodando ? bloco(STATUS.tarefa === 'canvas' ? {tipo:'aviso', t:'Termine o login na janela do Canvas.', s:'Ela fecha sozinha quando conectar.'} : STATUS.tarefa === 'baixar' ? {tipo:'aviso', t:'Baixando arquivos do Canvas…', s:'Acompanhe em Materiais.'} : {tipo:'aviso', t:'Buscando no SGA e no Canvas…', s:'Leva uns três minutos.'}) : ''}${STATUS.rodando && STATUS.tarefa === 'canvas' && STATUS.janela ? `<p><a class="btn cheio" id="abrir-janela" href="${esc(STATUS.janela)}" target="_blank" rel="noopener">Abrir a janela do Canvas</a></p>` : ''}${!STATUS.rodando && STATUS.erro ? bloco({tipo:'erro', t:STATUS.tarefa === 'canvas' ? 'O Canvas não foi conectado.' : STATUS.tarefa === 'baixar' ? 'O download não terminou.' : 'A atualização não terminou.', s:STATUS.erro}) : ''}${!STATUS.rodando && STATUS.tarefa === 'canvas' && !STATUS.erro ? bloco({tipo:'ok', t:'Canvas conectado.', s:'Clique em Atualizar agora.'}) : ''}${formContas()}
    <section class="caixa"><div class="rolagem"><table><thead><tr><th>Fonte</th><th>Situação</th><th>Última cópia boa</th></tr></thead><tbody>${linhas}</tbody></table></div></section>
    ${D?.avisos?.length ? bloco({tipo:'aviso', t:'Itens que o app não conseguiu ler por inteiro.', s:D.avisos.join('. ')}) : ''}
    ${D?.perfil ? `<p class="sub">Lido como: ${esc([D.perfil.curso, D.perfil.campus, TURNOS[D.perfil.turno]].filter(Boolean).join(', '))}.</p>` : ''}
    <p class="sub">Quando uma fonte falha, a última cópia boa continua valendo. Se o Canvas pedir confirmação em duas etapas, use Conectar Canvas.</p>`];
  }
};

/* ---------- telas de web/telas ---------- */
/* página de terceiros: isolada, sem scripts e sem buscar nada fora daqui */
const paginaSegura = (html, titulo = 'Conteúdo') => `<iframe class="pagina" sandbox="allow-popups allow-popups-to-escape-sandbox" referrerpolicy="no-referrer" title="${esc(titulo)}" srcdoc="${esc(`<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'"><base target="_blank"><style>body{font:14px/1.55 system-ui,sans-serif;color:#18181b;background:#fff;margin:14px;overflow-wrap:anywhere}img{max-width:100%}table{border-collapse:collapse}td,th{border:1px solid #ddd;padding:4px 8px}</style>${html ?? ''}`)}"></iframe>`;
/* só endereços http(s): um "javascript:" vindo de fora não vira link */
const linkFora = (url, texto) => /^https?:\/\//i.test(url ?? '') ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(texto)}</a>` : esc(texto);
function carregarModulo(nome){
  const atual = MODULOS[nome];
  if (atual && !atual.velho) return atual.espera;
  const novo = MODULOS[nome] = atual?.dados ? {dados: atual.dados} : {carregando:true};      /* o que já está na tela fica até o novo chegar */
  return novo.espera = buscarModulo(nome, novo);
}
async function buscarModulo(nome, novo){
  let r;
  try { r = await fetch(TELAS.find(t => t.modulo === nome)?.rota ?? `/api/modulo/${nome}`); r = r.ok ? {dados: await r.json()} : {falta:true}; } catch { r = {falta:true}; }
  if (MODULOS[nome] !== novo) return;                                                        /* a conta mudou no meio do caminho */
  MODULOS[nome] = r;
  if (TELAS.some(t => (t.modulo === nome || t.tambem === nome) && t.id === idDaTela())) desenhar(); else desenharCasca();
}
/* de quando é o que está na tela */
function copiaDe(s, fonte){                                     /* fonte: o nome dela, quando a tela junta duas */
  if (!s?.quando) return '';
  const de = fonte ? `${fonte}: ` : '';
  const dias = idadeEmDias(s.quando);
  if (!s.ok || s.mantida || dias >= 7) return bloco({tipo:'aviso', t:`${de}${de ? 'm' : 'M'}ostrando a cópia de ${s.quando}${dias > 0 ? `, ${emDias(-dias)}` : ''}.`, s:s.mensagem || 'Atualize em Dados para ver o que mudou.'});
  return `<p class="sub copia">${de ? `${esc(de)}atualizado` : 'Atualizado'} em ${esc(s.quando)}</p>`;
}
for (const t of TELAS) {
  telas[t.id] = () => {
    const fontes = [t.modulo, t.tambem].filter(Boolean);
    fontes.forEach(carregarModulo);
    const [m, outro] = fontes.map(f => MODULOS[f]), s = STATUS.fontes[t.modulo];
    if (m.carregando || outro?.carregando) return ['', vazio('Carregando…', '')];
    if (m.falta && !outro?.dados) return ['', vazio('Ainda não há dados aqui', s?.mensagem ? esc(s.mensagem) : 'Abra <a href="#dados">Dados</a> e clique em Atualizar agora.')];
    const [acoes, corpo] = t.desenhar(m.dados ?? null, t.estado, outro?.dados ?? null);
    return [acoes, fontes.map(f => copiaDe(STATUS.fontes[f], t.tambem && STATUS.modulos?.[f]?.[0])).join('') + corpo];
  };
}
/* devolve true se a ação era de uma tela */
function acaoDaTela(el){
  const t = TELAS.find(x => x.id === location.hash.slice(1)), nome = el?.dataset.acao;
  if (!t || !nome || !t.acoes[nome]) return false;
  t.acoes[nome](el, t.estado, MODULOS[t.modulo]?.dados);
  desenhar();
  return true;
}

/* ---------- abrir um item de outra tela ---------- */
let destino = null;                                             /* o que fazer quando a tela pedida abrir */
function irPara(id, preparar){
  destino = preparar;
  if (location.hash === `#${id}`) chegar(); else location.hash = id;      /* o hashchange chama chegar */
}
function chegar(){
  const preparar = destino;
  destino = aberta = menu = null;
  const alvo = preparar?.();
  desenhar(); scrollTo(0,0);
  if (preparar && !aberta) mostrar(alvo);
}
function mostrar(seletor){
  const el = seletor && document.querySelector(`#tela ${seletor}`);
  if (!el?.offsetParent) { document.querySelector('header h1').focus({preventScroll:true}); return; }
  el.closest('li, tr')?.classList.add('achado');               /* some no próximo desenho */
  el.scrollIntoView({block:'center'}); el.focus({preventScroll:true});
  if (document.activeElement !== el) document.querySelector('header h1').focus({preventScroll:true});      /* botão desligado ou texto não recebem foco */
}
async function abrirNaTela(id, item){
  const t = TELAS.find(t => t.id === id);
  if (!t) return;
  await Promise.all([t.modulo, t.tambem].filter(Boolean).map(carregarModulo));
  const dados = MODULOS[t.modulo]?.dados, outros = MODULOS[t.tambem]?.dados;
  irPara(id, () => (dados || outros) && item != null ? t.abrirItem?.(item, t.estado, dados ?? null, outros ?? null) : null);
}

/* o que a busca geral acha nas telas que saem de D: mesmo contrato de buscar e abrirItem das outras */
const soValor = (tabela, valores) => { TAB[tabela].filtros = Object.fromEntries(Object.entries(valores).map(([c, v]) => [c, {marcados:[String(v)], texto:''}])); };
const BUSCA_FIXA = {
  grade:{
    buscar:d => d.materias.map(m => ({titulo:m.nome, detalhe:`Matéria que falta, ${m.horas}h, ${m.periodo}º período`, texto:m.curto, item:m.id})),
    abrirItem(id){ aberta = id; }
  },
  turmas:{
    buscar:() => R.turmas.map(t => ({titulo:`${MAT(t.m).nome}, turma ${t.turma}`, detalhe:[R.horario(t), t.campus, t.curso].filter(Boolean).join(', '), texto:[MAT(t.m).curto, t.obs].filter(Boolean).join('\n'), item:t.key})),
    abrirItem(key){
      const t = R.PORKEY[key];
      if (!t) return;
      if (!R.podeEscolher(t, S)) soMeus = false;
      soValor('turmas', {materia:MAT(t.m).curto, turma:t.turma});
      return `:is([data-por=${JSON.stringify(key)}], [data-tirar=${JSON.stringify(t.m)}])`;
    }
  },
  optativas:{
    buscar:d => d.optativas.map(o => ({titulo:o.nome, detalhe:[o.horas && `${o.horas}h`, horarioOpt(o)].filter(Boolean).join(', '), texto:o.turmas.map(t => t.turma).join('\n'), item:o.nome})),
    abrirItem(nome){ soValor('optativas', {nome}); return `[data-opt=${JSON.stringify(nome)}]`; }
  },
  curso:{
    buscar:d => d.cursadas.map(c => ({titulo:c.nome, detalhe:[c.sem, `${c.horas}h`, c.nota == null ? 'sem nota' : `nota ${c.nota}`].join(', '), item:c.nome})),
    abrirItem(nome){ soValor('historico', {nome}); return 'table.dados tbody td'; }
  }
};

/* ---------- painel lateral e menus ---------- */
function desenharPainel(){
  const d = document.getElementById('painel');
  if (!aberta) { if (d.open) d.close(); return; }
  const m = MAT(aberta), p = S.plano[aberta];
  const situacao = t => R.doSem(S, S.sem, t.m).map(o => [o, R.problema(t,o)]).filter(x => x[1]).map(([o,pr]) => pr === 'choque' ? `Choca com ${MAT(o.m).curto}` : `Sem tempo de ir até ${MAT(o.m).curto}`);
  const ops = R.opcoes(aberta, S, true).map(o => [o, situacao(o)]).sort((a,b) => a[1].length - b[1].length);
  d.innerHTML = `<div class="topo"><div><h1 id="painel-t">${esc(m.nome)}</h1><p class="sub">${m.horas}h, turmas para ${SEM(S.sem)}</p></div><button class="btn mini" data-fechar aria-label="Fechar">${ic('x')}</button></div><div class="conteudo">
    ${p ? `<button class="btn" data-tirar="${esc(aberta)}">Tirar da grade</button>` : ''}
    ${ops.map(([o,av]) => `<button class="op" data-por="${esc(o.key)}" aria-pressed="${p?.key === o.key}"><span class="linha"><b>${R.horario(o)}</b>${etapaTag(o)}</span><small>${esc(o.campus)}, turma ${esc(o.turma)}, ${esc(o.curso)}${o.iguais.length ? ` (mais ${o.iguais.length} no mesmo horário)` : ''}</small>${o.obs ? `<small>${esc(o.obs)}</small>` : ''}${av.map(a => `<span class="mal">${esc(a)}</span>`).join('')}</button>`).join('') || vazio('Nenhuma turma nos seus horários', 'Marque mais períodos em "Quando posso ter aula".')}</div>`;
  if (!d.open) d.showModal();
}
function desenharMenu(){
  const caixa = document.getElementById('menu'), alvo = menu && document.querySelector(`[data-menu="${menu}"]`);
  const rolagem = caixa.querySelector('.menu-lista')?.scrollTop ?? 0;
  if (!alvo) { menu = null; caixa.hidden = true; caixa.innerHTML = ''; return; }
  caixa.innerHTML = menu === 'tarde'
    ? `<ul class="menu-lista">${[[true,'17:10','Só o último horário da tarde'],[false,'13:30','A tarde toda']].map(([v,h,t]) => `<li><button data-desde="${v ? 1 : 0}" aria-pressed="${S.desde17 === v}"><b>A partir de ${h}</b><small>${t}</small></button></li>`).join('')}</ul>`
    : MENUS[menu]();
  caixa.hidden = false;
  const lista = caixa.querySelector('.menu-lista'); if (lista) lista.scrollTop = rolagem;
  const r = (alvo.closest('.col') ?? alvo).getBoundingClientRect();
  caixa.style.left = `${Math.max(8, Math.min(r.left, innerWidth - caixa.offsetWidth - 8))}px`;
  caixa.style.top = `${r.bottom + 4}px`;
  caixa.style.maxHeight = `${Math.max(160, innerHeight - r.bottom - 12)}px`;
}

/* ---------- casca ---------- */
function marca(){
  if (D?.aluno) return `<a class="marca eu" href="#curso">${avatar()}<span><b>${esc(nomeCurto(D.aluno.nome))}</b><small>${esc(D.perfil.curso)}</small></span></a>`;
  return `<div class="marca eu"><i class="avatar">M</i><span><b>Matrícula</b>${D?.perfil?.curso ? `<small>${esc(D.perfil.curso)}</small>` : ''}</span></div>`;
}
/* Um iframe recriado volta ao topo: se a mesma página continua aberta, troca só o que está em volta dela. */
function trocarTela(tela, html){
  const t = document.createElement('template');
  t.innerHTML = html;
  const velho = tela.querySelector('iframe.pagina'), novo = t.content.querySelector('iframe.pagina');
  if (!velho || !novo || velho.srcdoc !== novo.srcdoc) { tela.innerHTML = html; return; }
  for (let a = tela, b = t.content; a !== velho; ) {
    const fica = [...a.childNodes].find(n => n.contains(velho)), entra = [...b.childNodes], meio = entra.find(n => n.contains(novo));
    if (fica.nodeName !== meio.nodeName) { tela.innerHTML = html; return; }
    for (const n of [...a.childNodes]) if (n !== fica) n.remove();
    fica.before(...entra.slice(0, entra.indexOf(meio)));
    fica.after(...entra.slice(entra.indexOf(meio) + 1));
    for (const {name} of [...fica.attributes]) if (!meio.hasAttribute(name)) fica.removeAttribute(name);
    for (const {name, value} of meio.attributes) if (fica.getAttribute(name) !== value) fica.setAttribute(name, value);
    a = fica; b = meio;
  }
}
function idDaTela(){
  const id = location.hash.slice(1) in telas ? location.hash.slice(1) : 'grade';
  return !D && !TELAS.some(t => t.id === id) ? 'dados' : id;
}
/* o menu só é refeito quando muda, para não tirar o foco de quem está nele */
let casca = '';
function contagemDe(id){
  const t = TELAS.find(t => t.id === id), dados = t?.contagem && MODULOS[t.modulo]?.dados, n = dados ? t.contagem(dados) : 0;
  return n ? `<small class="contagem">${n}<span class="so-leitor"> não ${n === 1 ? 'vista' : 'vistas'}</span></small>` : '';
}
function desenharCasca(){
  const id = idDaTela(), escuro = document.documentElement.dataset.theme === 'dark', menuLateral = document.querySelector('aside');
  const html = marca() + `<button id="abrir-busca" aria-haspopup="dialog" aria-keyshortcuts="Control+K /">${ic('busca')}Buscar<kbd>Ctrl K</kbd></button>` + GRUPOS.map(([g,ids]) => `<span class="grupo">${g}</span>` + ids.map(k => `<a href="#${k}" ${k === id ? 'aria-current="page"' : ''}>${ic(k)}${NOMES[k]}${contagemDe(k)}</a>`).join('')).join('') + `<button class="fim" id="tema" data-tema>${ic('tema')}${escuro ? 'Tema claro' : 'Tema escuro'}</button>`;
  if (html === casca) return;
  const sel = menuLateral.contains(document.activeElement) && comoAchar(document.activeElement);
  menuLateral.innerHTML = casca = html;
  if (sel) document.querySelector(sel)?.focus({preventScroll:true});
}
/* seletor que acha o mesmo elemento depois de a tela ser refeita */
const comoAchar = el => el?.id ? `#${CSS.escape(el.id)}` : el?.matches?.('aside a') ? `aside a[href="${el.getAttribute('href')}"]`
  : ['data-abrir','data-sem','data-disp','data-menu'].map(a => el?.hasAttribute?.(a) ? `[${a}="${el.getAttribute(a)}"]` : null).find(Boolean);
function desenhar(){
  const id = idDaTela(), escuro = S.tema ? S.tema === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  document.documentElement.dataset.theme = escuro ? 'dark' : 'light';
  const foco = document.activeElement, cursor = [foco?.selectionStart, foco?.selectionEnd];
  const naTela = foco && document.getElementById('tela').contains(foco);
  const sel = comoAchar(foco);
  const rolagens = [...document.querySelectorAll('#tela .rolagem')].map(e => e.scrollLeft);
  MENUS = {};
  const [acoes, corpo] = telas[id]();
  document.querySelector('header').innerHTML = `<h1 tabindex="-1">${NOMES[id]}</h1><div class="acoes">${acoes}</div>`;
  trocarTela(document.getElementById('tela'), corpo);
  document.querySelectorAll('#tela .rolagem').forEach((e, i) => e.scrollLeft = rolagens[i] ?? 0);
  desenharMenu();
  desenharCasca();                                              /* depois da tela: abrir Novidades zera a contagem */
  const el = sel && document.querySelector(sel);
  el?.focus({preventScroll:true});
  if (naTela && (!el || document.activeElement !== el)) document.querySelector('header h1').focus({preventScroll:true});      /* o que tinha o foco sumiu: a leitura recomeça no título */
  else if (el) {
    if (el.setSelectionRange && cursor[0] != null && el.type !== 'checkbox') el.setSelectionRange(...cursor);
  }
  if (D) desenharPainel(); else document.getElementById('painel').close?.();
}

function mudarPlano(mensagem, fazer){
  anterior = JSON.stringify(S.plano);
  fazer();
  const t = document.getElementById('toast');
  t.innerHTML = `<span>${esc(mensagem)}</span><button class="btn mini" data-desfazer>Desfazer</button>`;
  t.hidden = false;
  clearTimeout(mudarPlano.fim);
  mudarPlano.fim = setTimeout(() => t.hidden = true, 6000);
}

async function carregar(terminou = false){
  const [dados, status, contas, arquivos] = await Promise.all(['dados', 'status', 'contas', 'arquivos'].map(r => fetch(`/api/${r}`)));
  STATUS = await status.json();
  CONTAS = contas.ok ? await contas.json() : null;
  ARQUIVOS = await arquivos.json();
  ALT = null;
  for (const nome in MODULOS) MODULOS[nome].velho = true;
  if (dados.ok) {
    D = await dados.json();
    if (D.optativas.some(o => typeof o === 'string')) D.optativas = D.optativas.map(nome => ({nome, horas:null, turmas:[]}));   /* dados.json de antes desta versão */
    R = criarRegras(D);
    /* preferências de versões anteriores: "17:10" era um período à parte */
    if (!S.disp) { S.disp = R.dispPadrao(); S.desde17 = R.desde17Padrao(); }
    else if (S.desde17 === undefined) { S.desde17 = !S.disp.includes('tarde'); S.disp = [...new Set(S.disp.map(x => x === 'fim' ? 'tarde' : x))]; }
    delete S.cedo;
    if (!S.plano) S.plano = R.sugestao(S);
    S.opts = S.opts.filter(n => R.eletiva(n));
  } else D = R = null;
  desenhar();
  for (const t of TELAS) if (t.contagem) Promise.resolve(carregarModulo(t.modulo)).then(() => { const dados = MODULOS[t.modulo]?.dados; if (dados) t.atualizou?.(dados, terminou); });
  if (STATUS.rodando) setTimeout(acompanhar, 2000);        /* página recarregada no meio de uma tarefa */
}
/* sem resposta, status 0: quem chamou trata como recusa */
const enviar = (rota, corpo) => fetch(rota, {method:'POST', headers:{'X-PUC':'1'}, body:corpo && JSON.stringify(corpo)}).catch(() => { foraDoAr(); return {ok:false, status:0}; });
function foraDoAr(){
  Object.assign(STATUS, {rodando:false, erro:'O app foi fechado. Abra de novo (make run) e recarregue esta página.'});
  const t = document.getElementById('toast');
  t.textContent = STATUS.erro;
  t.hidden = false;
  clearTimeout(mudarPlano.fim);
}
async function iniciar(tarefa, corpo){
  const r = await enviar(`/api/${tarefa}`, corpo);
  if (r.ok || r.status === 409) { Object.assign(STATUS, {rodando:true, erro:'', tarefa}); setTimeout(acompanhar, 1000); }
  desenhar();
  return r.status;
}
/* grava o que foi digitado; a senha sai da memória da página assim que é salva */
async function salvarContas(){
  const outroAluno = rascunho.sga_usuario && CONTAS.sga.usuario && rascunho.sga_usuario !== CONTAS.sga.usuario;
  const outraConta = outroAluno || rascunho.canvas_usuario && CONTAS.canvas.usuario && rascunho.canvas_usuario !== CONTAS.canvas.usuario;
  const r = await enviar('/api/contas', rascunho);
  aviso = r.ok ? null : {tipo:'erro', t:'Não foi possível salvar.', s: r.status === 409 ? 'Espere a tarefa atual terminar.' : 'Confira os campos.'};
  if (r.ok) { rascunho = {}; CONTAS = await (await fetch('/api/contas')).json(); }
  if (r.ok && outraConta) { esquecerTelas(); zerarTabelas(); ARQUIVOS = {}; }
  if (r.ok && outroAluno) { S = {...padrao(), tema: S.tema}; D = R = null; salvar(); }   /* a grade salva era de outra pessoa */
  return r.ok;
}
async function acompanhar(falhas = 0){
  const antes = JSON.stringify(STATUS);
  try { STATUS = await (await fetch('/api/status')).json(); }
  catch {
    if (falhas < 2) setTimeout(acompanhar, 2000, falhas + 1); else { foraDoAr(); desenhar(); }
    return;
  }
  if (STATUS.rodando) { if (JSON.stringify(STATUS) !== antes && (STATUS.tarefa === 'baixar' || !TELAS.some(t => t.id === location.hash.slice(1)))) desenhar(); setTimeout(acompanhar, 2000); }
  else if (STATUS.tarefa === 'baixar') { ARQUIVOS = await (await fetch('/api/arquivos')).json(); desenhar(); }   /* nenhum outro dado mudou */
  else await carregar(true);
}

/* ---------- eventos ---------- */
const filtroDe = id => { const [t, c] = id.split(':'); return [TAB[t], c]; };
function ajustar(id, mudar){
  const [est, col] = filtroDe(id), f = {marcados:[], texto:'', ...est.filtros[col]};
  mudar(f);
  if (f.marcados.length || f.texto) est.filtros[col] = f; else delete est.filtros[col];
}
addEventListener('hashchange', chegar);
addEventListener('resize', () => desenharMenu());
addEventListener('scroll', e => { if (menu && !e.target.closest?.('#menu')) desenharMenu(); }, true);
addEventListener('keydown', e => {
  if (!menu) return;
  if (e.key === 'Escape' || (e.key === 'Enter' && e.target.dataset?.busca)) { e.preventDefault(); menu = null; desenhar(); }
});
document.getElementById('painel').addEventListener('close', () => { aberta = null; });
addEventListener('click', async e => {
  if (e.target.id === 'painel') { e.target.close(); return; }
  if (e.target.dataset?.busca) { if (menu !== e.target.dataset.busca) { menu = e.target.dataset.busca; desenhar(); } return; }
  const fora = menu && !e.target.closest('#menu, .col, [data-menu]');
  if (fora) menu = null;
  const b = e.target.closest('button');
  if (b && acaoDaTela(b)) return;
  if (!b) { if (fora) desenhar(); return; }
  const d = b.dataset;
  if (d.menu) menu = menu === d.menu ? null : d.menu;
  else if (d.ordenar) { const [t, c, dir] = d.ordenar.split(':'); TAB[t].ordem = TAB[t].ordem?.col === c && TAB[t].ordem.dir === +dir ? null : {col:c, dir:+dir}; }
  else if (d.limpar) { if (d.limpar.includes(':')) { const [est, col] = filtroDe(d.limpar); delete est.filtros[col]; } else TAB[d.limpar].filtros = {}; }
  else if (d.ficha) ajustar(d.ficha, f => { if (d.valor === undefined) f.texto = ''; else f.marcados = f.marcados.filter(v => v !== d.valor); });
  else if (d.desde !== undefined) { S.desde17 = d.desde === '1'; menu = null; }
  else if (d.abrir) { if (d.abrir.startsWith('opt:')) location.hash = 'optativas'; else aberta = d.abrir; }
  else if (d.fechar !== undefined) aberta = null;
  else if (d.por) { const t = R.PORKEY[d.por]; mudarPlano(`${MAT(t.m).curto}: turma ${t.turma} na grade`, () => S.plano[t.m] = {sem:S.sem, key:t.key}); aberta = null; }
  else if (d.tirar) { mudarPlano(`${MAT(d.tirar).curto} saiu da grade`, () => delete S.plano[d.tirar]); aberta = null; }
  else if (d.opttirar) S.opts = S.opts.filter(n => n !== d.opttirar);
  else if (d.sem) S.sem = +d.sem;
  else if (d.disp) S.disp = !S.disp.includes(d.disp) ? [...S.disp, d.disp] : S.disp.length > 1 ? S.disp.filter(x => x !== d.disp) : S.disp;
  else if (d.alt) {
    const a = alternativas(), n = a.lista.length, i = a.planos.findIndex(p => mesmoPlano(S.plano, p));
    const novo = i < 0 ? (+d.alt > 0 ? 0 : n - 1) : (i + +d.alt + n) % n;
    if (i < 0) mudarPlano(`Grade automática ${novo + 1} aplicada`, () => S.plano = {...a.planos[novo]});
    else S.plano = {...a.planos[novo]};
  }
  else if (d.sugerir !== undefined) mudarPlano('Grade sugerida aplicada', () => { S.plano = R.sugestao(S); S.sem = 1; });
  else if (d.desfazer !== undefined) { S.plano = JSON.parse(anterior); document.getElementById('toast').hidden = true; }
  else if (d.tema !== undefined) S.tema = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  else if (d.sync !== undefined) { aviso = null; await iniciar('sync'); return; }
  else if (d.synccanvas !== undefined) { aviso = null; await iniciar('sync-canvas'); return; }
  else if (d.conectar !== undefined) { if (await salvarContas()) await iniciar('canvas'); else desenhar(); return; }
  else if (d.copiar !== undefined) {
    const txt = doSem(1).sort((a,b) => a.etapa - b.etapa).map(t => `${etapaNome(t)}: ${t.turma} ${MAT(t.m).nome} (${R.horario(t)}, ${t.campus})`)
      .concat(R.optativasDe(S, 1).map(n => `Optativa: ${R.eletiva(n)?.turmas[0]?.turma ?? ''} ${n}`)).join('\n');
    (navigator.clipboard?.writeText(txt) ?? Promise.reject()).then(() => b.textContent = 'Lista copiada', () => b.textContent = 'O navegador não deixou copiar');
    return;
  }
  else if (!fora) return;
  salvar(); desenhar();
});
addEventListener('submit', async e => {
  if (!e.target.matches('[data-contas]')) return;
  e.preventDefault();
  if (await salvarContas()) await iniciar('sync'); else desenhar();
});
addEventListener('change', e => {
  const el = e.target;
  if (el.type !== 'text' && acaoDaTela(el)) return;        /* texto já foi tratado no input; aqui, redesenhar tiraria o campo da mão */
  if (el.dataset.marcar) ajustar(el.dataset.marcar, f => { f.marcados = el.checked ? [...f.marcados, el.value] : f.marcados.filter(v => v !== el.value); f.texto = ''; });
  else if (el.id === 'so-meus') soMeus = el.checked;
  else if (el.dataset.pedido) S.pedidos[el.dataset.pedido] = el.checked;
  else if (el.dataset.opt) S.opts = el.checked ? [...S.opts, el.dataset.opt] : S.opts.filter(x => x !== el.dataset.opt);
  else return;
  salvar(); desenhar();
});
/* acento em duas teclas: espera a letra pronta, senão o redesenho a corta no meio */
addEventListener('input', e => { if (!e.isComposing) digitou(e); });
addEventListener('compositionend', e => digitou(e));
function digitou(e){
  if (e.target.type === 'text' && acaoDaTela(e.target)) return;
  if (e.target.dataset.conta) { rascunho[e.target.dataset.conta] = e.target.value; return; }
  if (!e.target.dataset.busca) return;
  menu = e.target.dataset.busca;
  ajustar(menu, f => f.texto = e.target.value);
  desenhar();
}
carregar();
