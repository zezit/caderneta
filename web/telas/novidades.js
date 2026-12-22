/* Novidades: o que mudou em cada atualização, comparado em puc/novidades.py, e os alertas na área de trabalho. */
if (typeof registrarTela === 'undefined') { globalThis.registrarTela = () => {}; Object.assign(globalThis, require('../modulos.js')); }

/* tipo -> [novo, mudou], cada um no singular e no plural. Tipos com o mesmo texto contam juntos. */
const NOVIDADES_MATERIAL = [['material novo', 'materiais novos'], ['página atualizada', 'páginas atualizadas']];
const NOVIDADES_CONVERSA = ['conversa com mensagem nova', 'conversas com mensagem nova'], NOVIDADES_RESPOSTA = ['fórum com resposta nova', 'fóruns com resposta nova'];
const NOVIDADES_TIPOS = {
  aviso: [['aviso novo', 'avisos novos']],
  mensagem: [NOVIDADES_CONVERSA, NOVIDADES_CONVERSA],
  resposta: [NOVIDADES_RESPOSTA, NOVIDADES_RESPOSTA],
  nota: [['nota nova', 'notas novas'], ['nota alterada', 'notas alteradas']],
  tarefa: [['tarefa nova', 'tarefas novas'], ['prazo mudado', 'prazos mudados']],
  prova: [['prova nova no calendário', 'provas novas no calendário'], ['prova com data mudada', 'provas com data mudada']],
  evento: [['evento novo', 'eventos novos'], ['evento com data mudada', 'eventos com data mudada']],
  arquivo: NOVIDADES_MATERIAL, pagina: NOVIDADES_MATERIAL, link: NOVIDADES_MATERIAL,
  falta: [['matéria com faltas novas', 'matérias com faltas novas'], ['matéria com faltas alteradas', 'matérias com faltas alteradas']]
};
const NOVIDADES_PASSO = 50, NOVIDADES_CHAVE = 'puc-novidades-v1';
const novidadesRotulo = i => { const [novo, mudou] = NOVIDADES_TIPOS[i.tipo] ?? [['novidade', 'novidades']]; return i.mudou && mudou || novo; };

/* ---------- contas ---------- */
/* só quantidades: vai para a notificação, que qualquer um pode ver na tela. No máximo quatro partes. */
function novidadesResumo(itens){
  const n = new Map();
  for (const i of itens) { const r = novidadesRotulo(i); n.set(r, (n.get(r) ?? 0) + 1); }
  const partes = [...n], corte = partes.length > 4 ? 3 : 4, resto = partes.slice(corte).reduce((s, [, q]) => s + q, 0);
  const textos = partes.slice(0, corte).map(([r, q]) => `${q} ${r[q === 1 ? 0 : 1]}`);
  return new Intl.ListFormat('pt-BR').format(resto ? [...textos, `mais ${resto} novidades`] : textos);
}
const novidadesGrupos = itens => [...itens.reduce((m, i) => m.set(i.quando, [...m.get(i.quando) ?? [], i]), new Map())];
const novidadesNaoVistas = (itens, ate = '') => itens.filter(i => i.quando > ate).length;
function novidadesDetalhe({ tipo, detalhe, antes, mudou }){
  const valor = v => v === '' ? '' : isNaN(v) ? { complete: 'Cumprida', incomplete: 'Não cumprida' }[v] ?? v : (+v).toLocaleString('pt-BR', { maximumFractionDigits: 2 });
  const faltas = v => `${v} ${v === '1' ? 'falta' : 'faltas'}`;
  if (tipo === 'nota') return mudou ? `nota de ${valor(antes)} para ${valor(detalhe)}` : `nota ${valor(detalhe)}`;
  if (tipo === 'falta') return mudou ? `de ${antes} para ${faltas(detalhe)}` : `${faltas(detalhe)} no total`;
  if (tipo === 'tarefa') return !detalhe ? (mudou ? `agora sem prazo, antes era ${dataBR(antes)}` : 'sem prazo')
    : !mudou ? `prazo ${dataBR(detalhe)}` : antes ? `prazo mudou de ${dataBR(antes)} para ${dataBR(detalhe)}` : `prazo marcado para ${dataBR(detalhe)}`;
  if ((tipo === 'prova' || tipo === 'evento') && mudou) return `data mudou de ${dataBR(antes)} para ${dataBR(detalhe)}`;
  return detalhe && `em ${dataBR(detalhe)}`;
}

/* ---------- guardado no navegador: vistas até (o momento da última atualização vista) e se os alertas estão ligados ---------- */
const novidadesGuardado = () => { try { return JSON.parse(localStorage.getItem(NOVIDADES_CHAVE)) ?? {}; } catch { return {}; } };
const novidadesGuardar = mudar => { try { localStorage.setItem(NOVIDADES_CHAVE, JSON.stringify({ ...novidadesGuardado(), ...mudar })); } catch {} };

/* ---------- alertas ---------- */
const novidadesAlertas = () => typeof Notification === 'undefined' ? 'sem' : Notification.permission === 'denied' ? 'bloqueado'
  : Notification.permission === 'granted' && novidadesGuardado().alertas ? 'ligado' : 'desligado';
function novidadesAlertar(itens){
  if (!itens.length || novidadesAlertas() !== 'ligado') return;
  try {
    const n = new Notification('Novidades na PUC', { body: novidadesResumo(itens), tag: 'puc-novidades', lang: 'pt-BR' });      /* mesma tag: duas abas não avisam em dobro */
    n.onclick = () => { focus(); location.hash = 'novidades'; n.close(); };
  } catch {}                                                             /* navegador de celular recusa: a contagem no menu continua valendo */
}
let novidadesUltima = null;

/* ---------- desenho ---------- */
function novidadesLinha(i, n, ate){
  const [rotulo] = novidadesRotulo(i);
  return `<li><button class="novidades-item" id="novidades-${n}" data-acao="abrir" data-n="${n}"><i class="novidades-ponto">${i.quando > ate ? '<span class="so-leitor">Não vista</span>' : ''}</i>
    <span class="novidades-nome"><b>${esc(i.titulo)}</b><span class="sub">${esc([i.curso !== i.titulo && i.curso, novidadesDetalhe(i)].filter(Boolean).join(', '))}</span></span><span class="tag">${esc(rotulo[0].toUpperCase() + rotulo.slice(1))}</span></button></li>`;
}
const NOVIDADES_BOTAO = { sem: '<span class="sub">Este navegador não tem alertas</span>', bloqueado: '<span class="sub">Alertas bloqueados no navegador</span>',
  ligado: '<button class="btn" id="novidades-alertas" data-acao="alertas">Desativar alertas</button>', desligado: '<button class="btn" id="novidades-alertas" data-acao="alertas">Ativar alertas</button>' };

registrarTela({
  id: 'novidades', nome: 'Novidades', grupo: 'Dia a dia', ordem: 5, modulo: 'novidades', rota: '/api/novidades',
  icone: '<path d="M6 9a6 6 0 0 1 12 0c0 6 2 7 2 7H4s2-1 2-7"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  estado: { ate: null, limite: NOVIDADES_PASSO },
  contagem: d => novidadesNaoVistas(d.itens, novidadesGuardado().vistas),
  atualizou(d, terminou){
    const nova = d.itens[0]?.quando ?? '', antes = novidadesUltima;
    if (terminou && antes !== null) novidadesAlertar(d.itens.filter(i => i.quando > antes));
    if (antes === null || nova > antes) novidadesUltima = nova;
  },
  desenhar(d, estado){
    estado.ate ??= novidadesGuardado().vistas ?? '';                     /* o ponto fica enquanto a pessoa não sai da tela */
    if (d.itens.length && !document.hidden) novidadesGuardar({ vistas: d.itens[0].quando });
    const alertas = novidadesAlertas();
    const nota = { sem: '', bloqueado: 'Para receber alertas, libere as notificações deste endereço nas permissões do navegador. Eles só funcionam com o app aberto. ',
      ligado: 'Alertas ativados: ao terminar uma atualização com algo novo, aparece um aviso na área de trabalho. Só funciona com o app aberto no navegador. ', desligado: 'Com os alertas ativados, ao terminar uma atualização com algo novo, aparece um aviso na área de trabalho. Só funciona com o app aberto no navegador. ' }[alertas];
    let n = 0;
    const grupos = novidadesGrupos(d.itens.slice(0, estado.limite)).map(([quando, l]) => `<section class="caixa"><div class="topo"><h2>${dataBR(quando)}</h2><span class="sub">${esc(novidadesResumo(d.itens.filter(i => i.quando === quando)))}</span></div>
      <ul class="lista">${l.map(i => novidadesLinha(i, n++, estado.ate)).join('')}</ul></section>`).join('');
    const sobra = d.itens.length - estado.limite;
    return [NOVIDADES_BOTAO[alertas], `<p class="sub">${nota}O app não atualiza sozinho: use Atualizar agora em <a href="#dados">Dados</a>.</p>
      ${grupos || `<section class="caixa">${vazio('Nenhuma novidade ainda', 'O que aparecer ou mudar entre uma atualização e a seguinte fica aqui.')}</section>`}
      ${sobra > 0 ? `<div><button class="btn" id="novidades-mais" data-acao="mais">Mostrar mais</button> <span class="sub">${sobra === 1 ? 'falta 1' : `faltam ${sobra}`}</span></div>` : ''}`];
  },
  acoes: {
    abrir(el, estado, d){ const i = d.itens[+el.dataset.n]; abrirNaTela(i.tela, i.item); },
    mais(el, estado){ estado.limite += NOVIDADES_PASSO; },
    alertas(){
      if (novidadesAlertas() === 'ligado') return novidadesGuardar({ alertas: false });
      Notification.requestPermission().then(p => { novidadesGuardar({ alertas: p === 'granted' }); desenhar(); });
    }
  }
});
if (typeof addEventListener !== 'undefined' && typeof document !== 'undefined') {
  const estado = () => TELAS.find(t => t.id === 'novidades').estado;
  addEventListener('hashchange', () => { estado().ate = null; });
  document.addEventListener('visibilitychange', () => { if (!document.hidden && location.hash === '#novidades') desenhar(); });      /* chegou com a aba escondida: só agora foi vista */
}
if (typeof module !== 'undefined') module.exports = { novidadesResumo, novidadesGrupos, novidadesDetalhe, novidadesNaoVistas };
