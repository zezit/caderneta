/* A parte de faltas da tela Notas e faltas (notas.js). Vem do SGA; as contas ficam em funções puras. */
const faltasN = n => n.toLocaleString('pt-BR', { maximumFractionDigits: 2 });
const faltasQtd = (n, um, varios) => `${faltasN(n)} ${n === 1 ? um : varios}`;
const FALTAS_TAG = { tranquila: ['ok', 'Tranquilo'], atencao: ['warn', 'Atenção'], limite: ['warn', 'No limite'], estourou: ['bad', 'Passou do limite'], 'sem-aulas': ['', 'Sem aulas apuradas'] };

/* etiqueta e frase das faltas */
function faltasSituacao({ aulas, faltas }) {
  const c = faltasConta(aulas, faltas), acima = -c.resta, sobra = `ainda pode faltar ${faltasQtd(c.resta, 'aula', 'aulas')}.`;
  if (c.parcial) {
    const texto = { tranquila: sobra, atencao: sobra, limite: 'as faltas chegaram a 25%. O limite sobe se houver mais aulas.', estourou: 'as faltas passam de 25%. O limite sobe se houver mais aulas.' }[c.estado];
    return { ...c, tag: c.estado === 'tranquila' ? FALTAS_TAG.tranquila : ['warn', 'Parcial'], texto: `Contando só as aulas já lançadas, ${texto}` };
  }
  const texto = {
    tranquila: `A${sobra.slice(1)}`, atencao: `A${sobra.slice(1)}`, limite: 'Não pode faltar mais nenhuma aula.',
    estourou: `${acima === 1 ? 'É 1 falta' : `São ${acima} faltas`} acima do limite de ${c.limite} (25% das aulas). A situação oficial é a do SGA.`,
    'sem-aulas': 'O SGA ainda não mostra aulas desta disciplina.',
  }[c.estado];
  return { ...c, tag: FALTAS_TAG[c.estado], texto };
}
const faltasBarra = (d, s) => barra(s.parcial ? Math.min(d.faltas, s.limite) : d.faltas, s.limite);

/* na lista: quantas, o limite e a barra */
function faltasResumo(d) {
  const s = faltasSituacao(d);
  return `<strong>${d.faltas}</strong> ${d.aulas ? `<span class="sub">de ${s.limite}</span>` : ''}${faltasBarra(d, s)}<span class="sub ${s.tag[0] === 'ok' ? '' : s.tag[0]}">${s.estado === 'tranquila' ? faltasQtd(s.resta, 'falta sobrando', 'faltas sobrando') : s.tag[1]}</span>`;
}
/* na matéria aberta: a conta, os avisos e as datas */
function faltasCaixa(d, varias) {
  const s = faltasSituacao(d);
  const datas = d.datas.map(f => `<li><b>${faltasDia(f.data)}, ${dataBR(f.data)}</b> <span class="sub">${esc(f.hora)}</span><small>${f.faltas === f.aulas ? faltasQtd(f.faltas, 'falta', 'faltas') : `${faltasQtd(f.faltas, 'falta', 'faltas')} em ${faltasQtd(f.aulas, 'aula', 'aulas')}`}${f.situacao ? `, ${esc(f.situacao.toLowerCase())}` : ''}${f.pedido ? `. Pedido: ${esc(f.pedido.toLowerCase())}` : ''}</small></li>`).join('');
  return `<section class="caixa"><div class="topo"><h2>Faltas${varias ? `, turma ${esc(d.turma)}` : ''}</h2><span class="tag ${s.tag[0]}">${s.tag[1]}</span></div>
    <div class="faltas-conta"><p><strong>${d.faltas}</strong> <span class="sub">em ${faltasQtd(d.aulas, 'aula', 'aulas')} (${faltasN(d.percentual)}%)${d.aulas ? `, limite ${s.limite}` : ''}</span></p>${faltasBarra(d, s)}<p>${s.texto}</p></div>
    ${d.avisos.map(a => `<p class="faltas-aviso">${ic('aviso')}<span>${esc(a)}</span></p>`).join('')}
    ${datas ? `<ul class="faltas-datas">${datas}</ul>` : ''}</section>`;
}

/* ---------- contas ---------- */
/* frequência mínima de 75%: dá para faltar até 25% das aulas. Só inteiros, para o limite ser exato.
   `parcial`: as disciplinas têm 20, 40, 60, 80... aulas; outro total ainda pode crescer até o fim do semestre. */
function faltasConta(aulas, faltas) {
  if (!aulas) return { limite: 0, resta: 0, estado: 'sem-aulas', parcial: false };
  const limite = Math.floor(aulas / 4), resta = limite - faltas;
  return { limite, resta, parcial: aulas % 20 !== 0, estado: resta < 0 ? 'estourou' : resta === 0 ? 'limite' : faltas * 40 >= aulas * 7 ? 'atencao' : 'tranquila' };
}
const faltasDia = iso => ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'][new Date(`${iso}T00:00Z`).getUTCDay()];

if (typeof module !== 'undefined') module.exports = { faltasConta, faltasDia, faltasSituacao };
