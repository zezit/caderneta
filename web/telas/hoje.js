/* Hoje: o que tem prazo no Canvas. "Atrasada" depende do relógio, por isso é decidido aqui e não na montagem. */
if (typeof registrarTela === 'undefined') { globalThis.registrarTela = () => {}; Object.assign(globalThis, require('../modulos.js')); }

const HOJE_TIPOS = {tarefa:'tarefa', teste:'teste', forum:'fórum', evento:'evento', anotacao:'anotação', pagina:'página', outro:'item do planejador'};
const HOJE_ANTIGA = 60, HOJE_PRIMEIRAS = 20;
const hojeFeito = i => i.situacao === 'entregue' || i.situacao === 'corrigida';
/* mesmo formato das datas da montagem, para comparar como texto */
const hojeMinuto = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}T${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;

/* a data que vale: o prazo ou, sem ele, quando a entrega fecha; fechar antes do prazo também encerra a entrega */
const hojeVale = i => hojeFeito(i) || i.situacao === 'sem_entrega' ? i.quando : i.fecha && !(i.quando <= i.fecha && i.quando) ? i.fecha : i.quando;
const hojeFechou = (i, agora) => !!i.fecha && i.fecha < hojeMinuto(agora);

/* itens -> grupos da tela em ordem de data; o que já passou vai do mais recente para o mais antigo */
function hojeClassificar(itens, agora){
  const g = {atrasadas:[], hoje:[], semana:[], depois:[], semPrazo:[], antigas:[], naoEntregues:[], passaram:[], entregues:[]}, minuto = hojeMinuto(agora);
  for (const i of itens) {
    const vale = hojeVale(i), dias = vale ? diasAte(vale, agora) : null, zerada = i.situacao === 'nao_entregue';
    const grupo = hojeFeito(i) ? 'entregues' : zerada && hojeFechou(i, agora) ? 'naoEntregues' : dias === null ? (zerada ? 'atrasadas' : 'semPrazo')
      : (zerada || i.situacao === 'pendente' && i.exige === true) && vale < minuto ? (dias < -HOJE_ANTIGA ? 'antigas' : 'atrasadas')
      : dias < 0 ? 'passaram' : dias === 0 ? 'hoje' : dias <= 7 ? 'semana' : 'depois';
    g[grupo].push(i);
  }
  const ordenar = (l, data, s) => l.sort((a, b) => data(a) < data(b) ? -s : data(a) > data(b) ? s : 0);
  for (const n of ['hoje', 'semana', 'depois']) ordenar(g[n], hojeVale, 1);
  for (const n of ['atrasadas', 'antigas', 'naoEntregues', 'passaram']) ordenar(g[n], i => hojeVale(i) ?? '', -1);
  ordenar(g.entregues, i => i.quando ?? i.entregue_em ?? '', -1);
  return g;
}

function hojeResumo(itens, agora){
  const g = hojeClassificar(itens, agora);
  const espera = g.entregues.filter(i => i.situacao === 'entregue');
  const novas = espera.filter(i => { const d = i.entregue_em ?? i.quando; return !d || diasAte(d, agora) >= -HOJE_ANTIGA; });
  return {proximos: g.hoje.length + g.semana.length, atrasadas: g.atrasadas.length, fechadas: g.atrasadas.filter(i => hojeFechou(i, agora)).length,
    corrigir: novas.length, corrigirAntigas: espera.length - novas.length,
    ultimo: itens.filter(i => hojeVale(i) && hojeVale(i) < hojeMinuto(agora) && i.tipo !== 'evento' && i.tipo !== 'anotacao')
      .reduce((a, b) => a && hojeVale(a) > hojeVale(b) ? a : b, null)};
}

function hojeEtiqueta(i, agora){
  const tag = (texto, classe = '') => `<span class="tag ${classe}">${texto}</span>`;
  if (i.situacao === 'corrigida') return tag('Corrigida', 'ok');
  if (i.situacao === 'entregue') return tag('Aguardando correção');
  if (i.dispensada) return tag('Dispensada');
  if (i.situacao === 'sem_entrega') return ['tarefa', 'teste', 'forum'].includes(i.tipo) ? tag('Sem entrega no Canvas') : '';
  const fechou = hojeFechou(i, agora);
  if (i.situacao === 'nao_entregue' && fechou) return tag('Não entregue, nota lançada');
  if (fechou) return tag('Não aceita mais entrega');
  /* depois do prazo, ou sem ele, é o fechamento que conta; antes, só informa */
  const urgente = hojeVale(i) === i.fecha || hojeVale(i) < hojeMinuto(agora);
  return (i.situacao === 'nao_entregue' ? tag('Não entregue, nota lançada', 'warn') : '') + (i.refazer ? tag('Refazer', 'warn') : '')
    + (i.exige === null ? tag('Confira se há entrega') : '') + (i.fecha && i.fecha !== i.quando ? tag(`Fecha em ${dataBR(i.fecha)}`, urgente ? 'warn' : '') : '');
}

function hojeLinha(i, agora){
  const pontos = i.pontos == null ? '' : `${i.pontos.toLocaleString('pt-BR')} ${i.pontos === 1 ? 'ponto' : 'pontos'}`;
  const vale = hojeVale(i);
  const detalhes = [i.curso, i.semestre, HOJE_TIPOS[i.tipo], pontos, i.quando && vale !== i.quando && `prazo ${dataBR(i.quando)}`, i.entregue_em && `enviada em ${dataBR(i.entregue_em)}`].filter(Boolean).join(', ');
  return `<li class="hoje-item" data-id="${esc(i.id)}"><div class="hoje-quando"><b>${vale ? emDias(diasAte(vale, agora)) : 'sem prazo'}</b><span class="sub">${dataBR(vale)}</span></div>
    <div class="hoje-nome"><b>${linkFora(i.url, i.titulo || 'Sem título')}</b><span class="sub">${esc(detalhes)}</span></div><div class="hoje-tags">${hojeEtiqueta(i, agora)}</div></li>`;
}

/* busca geral: evento sai por Provas e calendário */
const hojeBuscar = d => d.itens.filter(i => i.tipo !== 'evento').map(i => ({titulo:i.titulo || 'Sem título', quando:i.quando, item:i.id,
  detalhe:[i.curso, i.semestre, HOJE_TIPOS[i.tipo], dataBR(i.quando) || 'sem prazo'].filter(Boolean).join(', ')}));
function hojeAbrirItem(id, estado, d){
  const i = d.itens.find(i => i.id === id), g = hojeClassificar(d.itens, new Date());
  if (!i) return;
  estado.abertos[Object.keys(g).find(k => g[k].includes(i))] = estado.todas = true;
  return `.hoje-item[data-id=${JSON.stringify(i.id)}] :is(a, b:not(:has(a)))`;
}

registrarTela({
  id:'hoje', nome:'Hoje', grupo:'Dia a dia', ordem:10, modulo:'hoje',
  buscar:hojeBuscar, abrirItem:hojeAbrirItem,
  icone:'<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4M16 2v4M8.5 15l2.5 2.5 4.5-4.5"/>',
  estado:{abertos:{}, todas:false},
  desenhar(d, estado){
    const agora = new Date(), g = hojeClassificar(d.itens, agora), r = hojeResumo(d.itens, agora);
    const linhas = l => `<ul class="lista">${l.map(i => hojeLinha(i, agora)).join('')}</ul>`;
    const secao = (titulo, sub, l) => l.length ? `<section class="caixa"><div class="topo"><h2>${titulo}</h2><span class="sub">${sub}</span></div>${linhas(l)}</section>` : '';
    const recolhido = (id, titulo, l) => {
      if (!l.length) return '';
      const aberto = !!estado.abertos[id], corte = id === 'entregues' && !estado.todas ? l.slice(0, HOJE_PRIMEIRAS) : l;
      return `<section class="caixa"><button class="hoje-abrir" id="hoje-${id}" data-acao="abrir" data-id="${id}" aria-expanded="${aberto}">${ic(aberto ? 'baixo' : 'dir')}<b>${titulo}</b><span class="sub">${l.length}</span></button>${
        aberto ? linhas(corte) + (corte.length < l.length ? `<div class="hoje-mais"><button class="btn mini" data-acao="todas">Mostrar todas</button></div>` : '') : ''}</section>`;
    };
    const u = r.ultimo, adiante = g.hoje.length + g.semana.length + g.depois.length;
    const nada = `<section class="caixa">${vazio('Nada com prazo pela frente', `${u ? `O último prazo foi em ${dataBR(hojeVale(u), false)}: ${esc(u.titulo || 'sem título')}${u.curso ? `, de ${esc(u.curso)}` : ''}. ` : ''}Tarefas novas aparecem aqui quando você atualizar os dados.`)}</section>`;
    const notas = [d.sem_data && `${d.sem_data} ${d.sem_data === 1 ? 'atividade sem prazo e sem entrega ficou' : 'atividades sem prazo e sem entrega ficaram'} fora da lista.`,
      d.fechados.length && `O Canvas não abriu as tarefas de: ${d.fechados.map(esc).join(', ')}.`].filter(Boolean);
    return ['', `<div class="numeros tres">
        <div><span class="sub">Próximos 7 dias</span><strong>${r.proximos}</strong><span class="sub">${g.depois.length ? `mais ${g.depois.length} depois` : 'nada depois disso'}</span></div>
        <div><span class="sub">Atrasadas</span><strong>${r.atrasadas}</strong><span class="sub">${r.fechadas ? `${r.fechadas} não ${r.fechadas === 1 ? 'aceita' : 'aceitam'} mais entrega` : `nos últimos ${HOJE_ANTIGA} dias`}</span></div>
        <div><span class="sub">A corrigir</span><strong>${r.corrigir}</strong><span class="sub">${r.corrigirAntigas ? `mais ${r.corrigirAntigas} de antes, sem nota` : 'entregues, esperando nota'}</span></div></div>`
      + secao('Atrasadas', `últimos ${HOJE_ANTIGA} dias`, g.atrasadas)
      + (adiante ? secao('Hoje', dataBR(hojeMinuto(agora), false), g.hoje) + secao('Esta semana', 'próximos 7 dias', g.semana) + secao('Depois', '', g.depois) : nada)
      + recolhido('semPrazo', 'Sem prazo definido', g.semPrazo)
      + recolhido('entregues', 'Entregues ou corrigidas', g.entregues)
      + recolhido('naoEntregues', 'Não entregues, com nota lançada', g.naoEntregues)
      + recolhido('passaram', 'Já passaram, sem entrega registrada no Canvas', g.passaram)
      + recolhido('antigas', `Atrasadas há mais de ${HOJE_ANTIGA} dias`, g.antigas)
      + (notas.length ? `<p class="estado quebra">${notas.join(' ')}</p>` : '')];
  },
  acoes:{
    abrir(el, estado){ estado.abertos[el.dataset.id] = !estado.abertos[el.dataset.id]; },
    todas(el, estado){ estado.todas = true; }
  }
});
if (typeof module !== 'undefined') module.exports = { hojeClassificar, hojeResumo, hojeLinha };
