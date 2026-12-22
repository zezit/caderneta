/* Provas e calendário: o mês com o que o Canvas marca e o arquivo .ics para levar ao celular. Mês atual e "o que vem" dependem do relógio, por isso saem daqui. */
if (typeof registrarTela === 'undefined') { globalThis.registrarTela = () => {}; Object.assign(globalThis, require('../modulos.js')); }

const PROVAS_TIPOS = {prova:['Prova','orange'], teste:['Teste','blue'], entrega:['Entrega','stone'], evento:['Evento','green']};
const PROVAS_MESES = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'];
const PROVAS_SEMANA = ['dom','seg','ter','qua','qui','sex','sáb'];
const PROVAS_POR_DIA = 3, PROVAS_ENTREGA_MIN = 30;

const provasDois = n => String(n).padStart(2, '0');
/* soma minutos a "2026-12-22T23:59" sem passar pelo fuso do navegador */
const provasSomar = (iso, min) => new Date(Date.parse(`${iso.length > 10 ? iso : iso + 'T00:00'}Z`) + min * 6e4).toISOString().slice(0, iso.length);
const provasAgora = d => `${d.getFullYear()}-${provasDois(d.getMonth() + 1)}-${provasDois(d.getDate())}T${provasDois(d.getHours())}:${provasDois(d.getMinutes())}`;
const provasNomeMes = mes => `${PROVAS_MESES[+mes.slice(5, 7) - 1]} de ${mes.slice(0, 4)}`;
const provasDiaSemana = dia => new Date(`${dia}T00:00Z`).getUTCDay();
const provasOutroMes = (mes, n) => { const m = +mes.slice(0, 4) * 12 + +mes.slice(5, 7) - 1 + n; return `${Math.floor(m / 12)}-${provasDois(m % 12 + 1)}`; };
const provasDistancia = (a, b) => (+b.slice(0, 4) - +a.slice(0, 4)) * 12 + +b.slice(5, 7) - +a.slice(5, 7);

/* primeiro e último dia; o que acaba à meia-noite não ocupa o dia seguinte */
const provasPeriodo = e => [e.inicio.slice(0, 10), (e.fim ? provasSomar(e.fim, -1) : e.inicio).slice(0, 10)];
const provasNoDia = (eventos, dia) => eventos.filter(e => { const [a, b] = provasPeriodo(e); return a <= dia && dia <= b; });
const provasNoMes = (eventos, mes) => eventos.filter(e => { const [a, b] = provasPeriodo(e); return a.slice(0, 7) <= mes && mes <= b.slice(0, 7); });
const provasQueVem = (eventos, agora) => { const minuto = provasAgora(agora); return eventos.filter(e => (e.fim ?? e.inicio) >= minuto.slice(0, e.inicio.length)); };

/* semanas de domingo a sábado; null fora do mês */
function provasSemanas(mes){
  const dias = new Date(Date.UTC(+mes.slice(0, 4), +mes.slice(5, 7), 0)).getUTCDate(), antes = provasDiaSemana(`${mes}-01`);
  const casas = Array.from({length: Math.ceil((antes + dias) / 7) * 7}, (_, i) => i < antes || i >= antes + dias ? null : `${mes}-${provasDois(i - antes + 1)}`);
  return Array.from({length: casas.length / 7}, (_, i) => casas.slice(i * 7, i * 7 + 7));
}
function provasMesMaisPerto(eventos, mes){
  const meses = [...new Set(eventos.map(e => e.inicio.slice(0, 7)))].sort().reverse();       /* o mais novo antes: ganha o empate */
  return meses.reduce((m, x) => m === null || Math.abs(provasDistancia(mes, x)) < Math.abs(provasDistancia(mes, m)) ? x : m, null);
}

const provasNumero = n => n.toLocaleString('pt-BR');
function provasDetalhes(e, agora){
  return [e.valor != null && `${provasNumero(e.valor)} ${e.valor === 1 ? 'ponto' : 'pontos'}`, e.tempoMin && `${provasNumero(e.tempoMin)} min para fazer`,
    e.tentativas > 0 && `${e.tentativas} ${e.tentativas === 1 ? 'tentativa' : 'tentativas'}`, e.tentativas === -1 && e.tipo === 'teste' && 'tentativas ilimitadas',
    e.abre && !e.fim && !(agora && e.abre <= provasAgora(agora)) && `abre em ${dataBR(e.abre)}`, e.soFecha && 'sem prazo: esta é a data em que fecha',
    e.diaInteiro && e.tipo !== 'evento' && 'horário não informado no Canvas'].filter(Boolean);
}

/* RFC 5545. `carimbo` é a hora em que o arquivo foi gerado: o mesmo carimbo gera o mesmo arquivo. */
function provasIcs(eventos, carimbo){
  const texto = s => String(s).replace(/\r\n?/g, '\n').replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g, '').replace(/[\\;,]/g, '\\$&').replace(/\n/g, '\\n');
  const compacta = iso => iso.replace(/[-:]/g, ''), hora = iso => `;TZID=America/Sao_Paulo:${compacta(iso)}00`;
  const octetos = new TextEncoder();
  /* 75 octetos por linha, contando o espaço que abre a continuação, sem partir uma letra */
  const dobrar = linha => {
    let saida = '', n = 0;
    for (const c of linha) {
      const t = octetos.encode(c).length;
      if (n + t > 75) { saida += '\r\n '; n = 1; }
      saida += c; n += t;
    }
    return saida;
  };
  const evento = e => {
    const [rotulo] = PROVAS_TIPOS[e.tipo], titulo = e.titulo || 'Sem título';
    const nome = (e.tipo === 'evento' || titulo.toLowerCase().includes(rotulo.toLowerCase()) ? titulo : `${rotulo}: ${titulo}`) + (e.curso ? ` (${e.curso})` : '');
    const detalhes = provasDetalhes(e);
    const quando = e.inicio.length === 10 ? [`DTSTART;VALUE=DATE:${compacta(e.inicio)}`, `DTEND;VALUE=DATE:${compacta(provasSomar(e.inicio, 1440))}`]
      : e.prazo ? [`DTSTART${hora(provasSomar(e.inicio, -PROVAS_ENTREGA_MIN))}`, `DTEND${hora(e.inicio)}`]
      : [`DTSTART${hora(e.inicio)}`, e.fim && `DTEND${hora(e.fim)}`];
    return ['BEGIN:VEVENT', `UID:${e.id}@pucminas.instructure.com`, `DTSTAMP:${carimbo.toISOString().slice(0, 19).replace(/[-:]/g, '')}Z`, ...quando,
      `SUMMARY:${texto(nome)}`, e.local && `LOCATION:${texto(e.local)}`, detalhes.length && `DESCRIPTION:${texto(detalhes.join('\n'))}`,
      /^https?:\/\/[\x21-\x7e]+$/i.test(e.url) && `URL:${e.url}`, e.prazo && 'TRANSP:TRANSPARENT', 'END:VEVENT'].filter(Boolean);      /* prazo não deixa a agenda "ocupada" */
  };
  /* sem horário de verão desde 2019: um fuso só basta */
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Caderneta//Provas e calendario//PT', 'CALSCALE:GREGORIAN', 'BEGIN:VTIMEZONE', 'TZID:America/Sao_Paulo', 'BEGIN:STANDARD',
    'DTSTART:19700101T000000', 'TZOFFSETFROM:-0300', 'TZOFFSETTO:-0300', 'TZNAME:-03', 'END:STANDARD', 'END:VTIMEZONE', ...eventos.flatMap(evento), 'END:VCALENDAR'].map(l => dobrar(l) + '\r\n').join('');
}

/* ---------- desenho ---------- */
const provasCor = tipo => `style="--c:var(--${PROVAS_TIPOS[tipo][1]})"`;
const provasHora = e => {
  if (e.diaInteiro) return e.tipo === 'evento' ? 'dia inteiro' : 'sem horário';
  const [a, b] = provasPeriodo(e), h = e.inicio.slice(11);
  return !e.fim ? (e.prazo ? `até ${h}` : h) : a === b ? `${h} às ${e.fim.slice(11)}` : `${h}, até ${b.slice(8)}/${b.slice(5, 7)}`;
};
function provasEtiqueta(e, agora){
  const tag = (texto, classe = '') => `<span class="tag ${classe}">${texto}</span>`;
  if (e.situacao === 'corrigida') return tag('Corrigida', 'ok');
  if (e.situacao === 'entregue') return tag('Entregue', 'ok');
  if (e.situacao === 'dispensada') return tag('Dispensada');
  if (!provasQueVem([e], agora).length) return e.situacao === 'pendente' ? tag('Sem entrega registrada', 'warn') : '';
  return tag(emDias(Math.max(0, diasAte(e.inicio, agora))));
}
function provasLinha(e, agora){
  const dia = e.inicio.slice(0, 10), detalhes = [e.curso, ...provasDetalhes(e, agora), e.local].filter(Boolean).join(', ');
  return `<li class="provas-item"><div class="provas-quando"><b>${PROVAS_SEMANA[provasDiaSemana(dia)]}, ${dia.slice(8)}/${dia.slice(5, 7)}</b><span class="sub">${provasHora(e)}</span></div>
    <div class="provas-nome"><b>${linkFora(e.url, e.titulo || 'Sem título')}</b><span class="sub">${esc(detalhes)}</span>
    <div class="provas-tags"><span class="tag"><i class="provas-ponto" ${provasCor(e.tipo)}></i>${PROVAS_TIPOS[e.tipo][0]}</span>${provasEtiqueta(e, agora)}</div></div></li>`;
}
function provasCasa(dia, eventos, estado, hoje){
  if (!dia) return '<div class="provas-dia fora"></div>';
  const l = provasNoDia(eventos, dia), numero = `<span class="provas-n${dia === hoje ? ' hoje' : ''}">${+dia.slice(8)}</span>`;
  if (!l.length) return `<div class="provas-dia">${numero}</div>`;
  const nome = `${+dia.slice(8)} de ${PROVAS_MESES[+dia.slice(5, 7) - 1]}${dia === hoje ? ', hoje' : ''}: ${l.length} ${l.length === 1 ? 'item' : 'itens'}`;
  const corte = l.length > PROVAS_POR_DIA ? PROVAS_POR_DIA - 1 : l.length;
  return `<button class="provas-dia" id="provas-${dia}" data-acao="dia" data-id="${dia}" aria-pressed="${estado.dia === dia}" aria-label="${nome}">${numero}<span class="provas-marcas">${
    l.map((e, i) => `<span class="provas-marca${i >= corte ? ' extra' : ''}"><i class="provas-ponto" ${provasCor(e.tipo)}></i><span>${esc(e.titulo || 'Sem título')}</span></span>`).join('')}${
    l.length > corte ? `<span class="provas-mais">mais ${l.length - corte}</span>` : ''}</span></button>`;
}

registrarTela({
  id:'provas', nome:'Provas e calendário', grupo:'Dia a dia', ordem:15, modulo:'provas',
  icone:'<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4M16 2v4M8 13h.01M12 13h.01M16 13h.01M8 17h.01M12 17h.01"/>',
  estado:{mes:null, dia:null, tudo:false},
  desenhar(d, estado){
    const agora = new Date(), hoje = provasAgora(agora).slice(0, 10), mes = estado.mes ?? hoje.slice(0, 7);
    const fora = ['prova', 'teste', 'entrega', 'evento'].filter(t => d.semData[t]).map(t => `${d.semData[t]} ${PROVAS_TIPOS[t][0].toLowerCase()}${d.semData[t] === 1 ? '' : 's'}`);
    const notas = [fora.length && `Sem data no Canvas, por isso fora do calendário: ${fora.join(', ')}.`,
      d.fechados.tarefas.length && `O Canvas não abriu as tarefas de: ${d.fechados.tarefas.map(esc).join(', ')}.`,
      d.fechados.testes.length && `A lista de testes está fechada em: ${d.fechados.testes.map(esc).join(', ')}. Desses, aparecem só os testes que também são tarefa.`,
      d.fechados.eventos && 'O Canvas não abriu parte dos eventos do calendário.'].filter(Boolean);
    const rodape = notas.length ? `<p class="estado quebra">${notas.join(' ')}</p>` : '';
    if (!d.eventos.length) return ['', `<section class="caixa">${vazio('Nada com data no Canvas', 'Provas, testes e entregas aparecem aqui quando um professor marcar a data e você atualizar os dados.')}</section>${rodape}`];

    const doMes = provasNoMes(d.eventos, mes), lista = estado.dia ? provasNoDia(d.eventos, estado.dia) : doMes;
    const seta = (n, icone, nome) => `<button class="btn mini" id="provas-${nome}" data-acao="ir" data-id="${provasOutroMes(mes, n)}" aria-label="Mês ${nome}">${ic(icone)}</button>`;
    const perto = provasMesMaisPerto(d.eventos, mes), nadaNoMes = !doMes.length && `${vazio(`Nada em ${provasNomeMes(mes)}`, `O mês mais perto com algo marcado é ${provasNomeMes(perto)}.`)}
      <div class="provas-ir"><button class="btn" data-acao="ir" data-id="${perto}">Ver ${provasNomeMes(perto)}</button></div>`;
    const baixar = estado.tudo ? d.eventos : provasQueVem(d.eventos, agora);
    const escolha = (tudo, nome) => `<button id="provas-tudo-${tudo}" data-acao="escolher" data-id="${tudo}" aria-pressed="${estado.tudo === tudo}">${nome}</button>`;
    return ['', `<div class="provas-corpo"><section class="caixa">
        <div class="topo"><h2 class="provas-mes" aria-live="polite">${provasNomeMes(mes)}</h2><div class="provas-setas"><button class="btn mini" id="provas-hoje" data-acao="hoje">Hoje</button>${seta(-1, 'esq', 'anterior')}${seta(1, 'dir', 'seguinte')}</div></div>
        <div class="provas-grade">${PROVAS_SEMANA.map(s => `<span class="provas-cab">${s}</span>`).join('')}${provasSemanas(mes).flat().map(dia => provasCasa(dia, doMes, estado, hoje)).join('')}</div>
        <div class="rodape">${Object.values(PROVAS_TIPOS).map(([nome, cor]) => `<span><i class="provas-ponto" style="--c:var(--${cor})"></i>${nome}</span>`).join('')}</div></section>
      <section class="caixa provas-lista"><div class="topo"><h2>${estado.dia ? `${+estado.dia.slice(8)} de ${PROVAS_MESES[+estado.dia.slice(5, 7) - 1]}` : 'No mês'}</h2>${
        estado.dia ? '<button class="btn mini" data-acao="mes">Ver o mês todo</button>' : `<span class="sub">${doMes.length} ${doMes.length === 1 ? 'item' : 'itens'}</span>`}</div>
        ${nadaNoMes || `<ul class="lista">${lista.map(e => provasLinha(e, agora)).join('')}</ul>`}</section>
      <section class="caixa"><div class="topo"><h2>Levar para o celular</h2></div><div class="provas-baixar">
        <div class="provas-escolha"><span class="seg" role="group" aria-label="O que vai no arquivo">${escolha(false, 'Só o que vem')}${escolha(true, 'Tudo')}</span>
        <button class="btn" id="provas-baixar" data-acao="baixar" ${baixar.length ? '' : 'disabled'}>${ic('desce')}Baixar calendário (.ics)</button></div>
        <p class="sub">${baixar.length ? `${baixar.length} ${baixar.length === 1 ? 'evento' : 'eventos'}. ` : 'Não há nada marcado daqui para a frente. '}No iPhone, abra o arquivo e toque em Adicionar tudo; no Android, importe-o no site do Google Agenda pelo computador e ele aparece no celular.</p>
      </div></section></div>${rodape}`];
  },
  /* prova, evento e teste sem tarefa: as entregas saem por Hoje */
  buscar:d => d.eventos.filter(e => e.tipo === 'prova' || e.tipo === 'evento' || e.tipo === 'teste' && e.situacao === null).map(e => ({titulo:e.titulo || 'Sem título', quando:e.inicio, item:e.id,
    detalhe:[PROVAS_TIPOS[e.tipo][0], e.curso, dataBR(e.inicio), e.local].filter(Boolean).join(', ')})),
  abrirItem(id, estado, d){
    const e = d.eventos.find(e => e.id === id);
    if (!e) return;
    estado.dia = e.inicio.slice(0, 10); estado.mes = estado.dia.slice(0, 7);
    return `.provas-nome a[href=${JSON.stringify(e.url)}]`;
  },
  acoes:{
    ir(el, estado){ estado.mes = el.dataset.id; estado.dia = null; },
    hoje(el, estado){ estado.mes = estado.dia = null; },
    mes(el, estado){ estado.dia = null; },
    dia(el, estado){ estado.dia = estado.dia === el.dataset.id ? null : el.dataset.id; },
    escolher(el, estado){ estado.tudo = el.dataset.id === 'true'; },
    baixar(el, estado, d){
      const agora = new Date(), url = URL.createObjectURL(new Blob([provasIcs(estado.tudo ? d.eventos : provasQueVem(d.eventos, agora), agora)], {type:'text/calendar;charset=utf-8'}));
      Object.assign(document.createElement('a'), {href:url, download:'provas-e-calendario.ics'}).click();
      setTimeout(() => URL.revokeObjectURL(url), 1e4);
    }
  }
});
if (typeof module !== 'undefined') module.exports = { provasIcs, provasPeriodo, provasSemanas, provasNoDia, provasMesMaisPerto, provasQueVem };
