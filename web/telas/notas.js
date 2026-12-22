/* Notas e faltas: as notas vêm do Canvas, as faltas do SGA (faltas.js), casadas pelo nome da matéria. A nota oficial é a do SGA. */
if (typeof registrarTela === 'undefined') { globalThis.registrarTela = () => {}; globalThis.Tabela ??= require('../tabela.js'); }

const NOTAS_MINIMO = 60;
const NOTAS_SITUACAO = {avaliada:['Avaliada','ok'], entregue:['Entregue, sem nota',''], em_correcao:['Em correção',''], nao_entregue:['Não entregue','bad'],
  sem_nota:['Sem nota',''], dispensada:['Dispensada',''], nao_vale:['Não vale nota','']};
const NOTAS_CONCEITO = {complete:'Cumprida', incomplete:'Não cumprida'};
const notasNumero = v => v.toLocaleString('pt-BR', {maximumFractionDigits:2});
const notasPlural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;
const notasMedia = c => { const m = notasPercentual(c); return m == null ? 'Sem média' : `${notasNumero(m)}%`; };
const notasAviso = 'Notas do Canvas e faltas do SGA. A média é do que já tem nota; o resultado oficial é o do SGA.';

/* busca geral: a matéria e cada atividade dela, com os comentários */
const notasBuscar = d => d.cursos.flatMap(c => [
  {titulo:c.nome, detalhe:[c.semestre, ...c.professores].filter(Boolean).join(', '), item:[c.id]},
  ...c.atividades.map(a => ({titulo:a.nome, quando:a.quando, item:[c.id, a.id], texto:a.comentarios.map(x => x.texto).join('\n'),
    detalhe:[c.nome, c.semestre, a.nota == null ? NOTAS_SITUACAO[a.situacao][0] : `nota ${notasNumero(a.nota)}${a.valor == null ? '' : ` de ${notasNumero(a.valor)}`}`].filter(Boolean).join(', ')}))]);
/* o SGA escreve o nome em maiúsculas e nem sempre diz o semestre: vale o das outras matérias em curso e, sem nenhum, o mais novo do Canvas.
   Matéria do SGA sem espaço no Canvas aparece só com as faltas. */
function notasMaterias(dados, sga){
  const nome = s => Tabela.norm(s).replace(/\s+/g, ' ').trim(), cursos = dados?.cursos ?? [], disciplinas = sga?.disciplinas ?? [];
  const comum = disciplinas.find(d => d.ano), atual = comum ? `${comum.ano}/${comum.semestre}` : cursos[0]?.semestre ?? '';
  const materias = cursos.map(c => ({id:String(c.id), nome:c.nome, semestre:c.semestre, curso:c, faltas:[]}));
  for (const d of disciplinas) {
    const semestre = d.ano ? `${d.ano}/${d.semestre}` : atual, minha = m => m.semestre === semestre && nome(m.nome) === nome(d.nome);
    const m = materias.find(minha);
    if (m) m.faltas.push(d); else materias.push({id:`sga-${d.turma}`, nome:d.nome, semestre, curso:null, faltas:[d]});
  }
  return materias.map((m, i) => [m, i]).sort(([a, i], [b, j]) => a.semestre < b.semestre ? 1 : a.semestre > b.semestre ? -1 : nome(a.nome) < nome(b.nome) ? -1 : nome(a.nome) > nome(b.nome) ? 1 : i - j).map(([m]) => m);
}
/* item: [curso, atividade?] do Canvas ou "turma nome" do SGA */
function notasAbrirItem(item, estado, d, sga){
  const [curso, atividade] = Array.isArray(item) ? item : [];
  const m = notasMaterias(d, sga).find(m => curso == null ? m.faltas.some(f => `${f.turma} ${f.nome}` === item) : m.id === String(curso));
  if (!m) return;
  delete TAB[`notas-${m.id}`];                                  /* um filtro antigo esconderia a linha */
  estado.curso = m.id;
  estado.linha = atividade == null ? null : String(atividade);
  return atividade == null ? undefined : `#notas-a-${atividade}`;
}

registrarTela({
  buscar:notasBuscar, abrirItem:notasAbrirItem,
  id:'notas', nome:'Notas e faltas', grupo:'Curso', ordem:10, modulo:'notas', tambem:'faltas', icone:'<path d="M4 20h16M7 16v-5M12 16V5M17 16v-8"/>',
  estado:{curso:null, linha:null},
  desenhar(dados, estado, sga){
    const materias = notasMaterias(dados, sga), m = materias.find(m => m.id === estado.curso);
    return m ? ['<button class="btn" data-acao="voltar">Todas as matérias</button>', notasMateria(m, estado)]
      : [`<span class="tag">${notasPlural(materias.length, 'matéria', 'matérias')}</span>`, notasLista(materias, dados, sga)];
  },
  acoes:{
    abrir(el, estado){ estado.curso = el.dataset.id; estado.linha = null; scrollTo(0, 0); },
    voltar(el, estado){ estado.curso = estado.linha = null; scrollTo(0, 0); },
    linha(el, estado){ estado.linha = estado.linha === el.dataset.id ? null : el.dataset.id; }
  }
});

function notasLista(materias, dados, sga){
  const fora = [[dados?.semAtividade ?? [], 'espaço sem nenhuma atividade', 'espaços sem nenhuma atividade'], [dados?.fechados ?? [], 'espaço com as atividades fechadas', 'espaços com as atividades fechadas']]
    .filter(([l]) => l.length).map(([l, um, varios]) => `<p class="sub">${notasPlural(l.length, um, varios)}: ${esc(l.join(', '))}.</p>`).join('');
  const nota = c => {
    if (!c) return `<span class="sub">${dados ? 'Sem notas no Canvas' : 'Notas ainda não lidas'}</span>`;
    const p = c.pontos;
    return `<strong>${notasMedia(c)}</strong>${barra(Math.min(100, notasPercentual(c) ?? 0), 100)}<span class="sub">${p.distribuidos ? `${notasNumero(p.obtidos)} de ${notasNumero(p.distribuidos)} pontos` : 'Sem pontos'}</span>`;
  };
  const linha = m => `<li><button class="item notas-item" data-acao="abrir" data-id="${esc(m.id)}">
      <span><b>${esc(m.nome)}</b><span class="sub">${esc(m.curso ? m.curso.professores.join(', ') : `Turma ${m.faltas[0].turma}`)}</span></span>
      <span class="notas-medida">${m.faltas.length ? `<span class="notas-rotulo">Faltas </span>${m.faltas.map(faltasResumo).join('')}` : ''}</span>
      <span class="notas-medida"><span class="notas-rotulo">Média </span>${nota(m.curso)}</span></button></li>`;
  const semestres = [...new Set(materias.map(m => m.semestre))].map(s => [s, materias.filter(m => m.semestre === s)]);
  return `<p class="sub">${notasAviso}</p>
  ${sga ? '' : '<p class="sub">As faltas ainda não foram lidas do SGA.</p>'}
  ${semestres.map(([s, l]) => `<section class="caixa"><div class="topo notas-topo"><h2>${esc(s || 'Sem semestre')}</h2><span class="sub">${l.some(m => m.faltas.length) ? 'Faltas' : ''}</span><span class="sub">Média</span></div><ul class="lista">${l.map(linha).join('')}</ul></section>`).join('')
    || vazio('Nenhuma matéria por aqui', 'O Canvas ainda não tem atividades e o SGA não mostra disciplinas em curso.')}${fora}`;
}
const notasMateria = (m, estado) => m.curso ? notasCurso(m.curso, estado, m.faltas) : `<div><h2 class="notas-titulo">${esc(m.nome)}</h2><p class="sub">${esc([m.semestre, `turma ${m.faltas[0].turma}`].filter(Boolean).join(', '))}</p></div>
  <p class="sub">Esta matéria não tem notas no Canvas.</p>${m.faltas.map(f => faltasCaixa(f)).join('')}`;

function notasCurso(c, estado, faltas = []){
  const r = notasPrecisa(c), v = notasVeredito(c, r), unidade = c.comPesos ? 'já com o peso dos grupos' : `de ${notasNumero(r.total)} distribuídos`;
  const tab = tabela(`notas-${c.id}`, notasColunas(estado), c.atividades, vazio('Nada com esses filtros', 'Apague algum filtro para ver as atividades.'));
  return `<div><h2 class="notas-titulo">${esc(c.nome)}</h2><p class="sub">${esc([c.semestre, ...c.professores].filter(Boolean).join(', '))}</p><p class="sub">${notasAviso}</p></div>
  <div class="numeros">
    <div><span class="sub">Média no Canvas</span><strong>${notasMedia(c)}</strong><span class="sub">só do que já tem nota</span></div>
    <div><span class="sub">Pontos obtidos</span><strong>${notasNumero(r.obtidos)}</strong><span class="sub">${unidade}</span></div>
    <div><span class="sub">Pontos ainda sem nota</span><strong>${notasNumero(r.semNota)}</strong><span class="sub">${unidade}</span></div>
    <div><span class="sub">Quanto preciso para ${NOTAS_MINIMO}</span><strong>${v.quadro}</strong><span class="sub">${v.legenda}</span></div>
  </div>
  ${bloco(v)}
  ${faltas.map(f => faltasCaixa(f, faltas.length > 1)).join('')}
  ${c.grupos.length > 1 ? `<section class="caixa"><div class="topo"><h2>Grupos</h2><span class="sub">${c.comPesos ? 'cada grupo tem um peso na nota' : 'sem peso: valem os pontos'}</span></div>
    <ul class="lista notas-grupos">${c.grupos.map(g => `<li><span><b>${esc(g.nome)}</b>${g.peso == null ? '' : ` <span class="tag">peso ${notasNumero(g.peso)}%</span>`}</span><span class="sub">${g.pontos.distribuidos ? `${notasNumero(g.pontos.obtidos)} de ${notasNumero(g.pontos.distribuidos)} pontos` : 'nada que conte pontos'}</span>${barra(Math.min(g.pontos.obtidos, g.pontos.distribuidos), g.pontos.distribuidos)}</li>`).join('')}</ul></section>` : ''}
  <section class="caixa"><div class="topo"><h2>Atividades</h2><span class="sub">${tab.total} de ${c.atividades.length}</span></div>${tab.html}</section>
  ${c.semComentarios ? '<p class="sub">O Canvas não abriu os comentários deste curso.</p>' : ''}`;
}

function notasColunas(estado){
  const nota = a => a.conceito ? NOTAS_CONCEITO[a.conceito] ?? a.conceito : a.nota == null ? 'Sem nota' : notasNumero(a.nota);
  const ordenavel = v => v == null ? '' : (v + 1e6).toFixed(4);          // o comparador trata "8.25" como maior que "8.5"
  const dia = v => v === 'Sem prazo' ? 1e9 : +v.split('/').reverse().join('');
  return [
    {id:'nome', nome:'Atividade', largura:250, classe:'notas-nome', valor:a => a.nome, celula:a => {
      const aberta = estado.linha === String(a.id);
      return `<button class="notas-abrir" id="notas-a-${a.id}" data-acao="linha" data-id="${a.id}" aria-expanded="${aberta}">${ic(aberta ? 'baixo' : 'dir')}<span>${esc(a.nome)}</span></button>${aberta ? notasDetalhe(a) : ''}`;
    }},
    {id:'grupo', nome:'Grupo', largura:130, valor:a => a.grupo, celula:a => esc(a.grupo)},
    {id:'prazo', nome:'Prazo', largura:105, valor:a => dataBR(a.quando, false) || 'Sem prazo', ordem:a => a.quando ?? '9999', ordemValor:dia, celula:a => dataBR(a.quando, false) || '<span class="sub">Sem prazo</span>'},
    {id:'nota', nome:'Nota', largura:95, classe:'num', valor:nota, ordem:a => ordenavel(a.nota), celula:a => a.nota == null && !a.conceito ? '<span class="sub">Sem nota</span>' : `${esc(nota(a))}${a.conceito && a.nota != null ? `<small>${notasNumero(a.nota)}</small>` : ''}`},
    {id:'valor', nome:'Valor', largura:95, classe:'num', valor:a => a.valor == null ? 'Sem valor' : notasNumero(a.valor), ordem:a => ordenavel(a.valor), celula:a => a.valor == null ? '<span class="sub">Sem valor</span>' : notasNumero(a.valor)},
    {id:'situacao', nome:'Situação', largura:140, valor:a => [NOTAS_SITUACAO[a.situacao][0], ...(notasFora(a) ? [notasFora(a)] : [])], celula:a => `<span class="tag ${NOTAS_SITUACAO[a.situacao][1]}">${NOTAS_SITUACAO[a.situacao][0]}</span>${notasFora(a) ? `<small>${notasFora(a)}</small>` : ''}`},
    {id:'comentarios', nome:'Comentários', largura:125, classe:'num', valor:a => a.comentarios.length ? String(a.comentarios.length) : 'Nenhum', ordem:a => String(a.comentarios.length), celula:a => a.comentarios.length || '<span class="sub">Nenhum</span>'}
  ];
}
/* dispensada e sem valor já dizem isso na própria situação */
const notasFora = a => a.conta || a.situacao === 'dispensada' || a.situacao === 'nao_vale' ? '' : a.reavaliacao ? 'Fora da soma' : 'Não conta na média';

function notasDetalhe(a){
  const fatos = [a.quando && `Prazo: ${dataBR(a.quando)}`, a.entregueEm ? `Entregue em ${dataBR(a.entregueEm)}${a.atraso ? `, com ${notasAtraso(a.atraso)} de atraso` : ''}` : 'Sem entrega pelo Canvas',
    a.parcial != null && `Nota parcial: ${notasNumero(a.parcial)}, ainda em correção`].filter(Boolean);
  const texto = t => /^https?:\/\/\S+$/i.test(t) ? linkFora(t, t) : esc(t);
  return `<div class="notas-detalhe"><p class="sub">${fatos.map(esc).join('<br>')}</p>
    ${a.comentarios.map(c => `<div class="notas-fala"><b>${c.meu ? 'Você' : esc(c.autor || 'Sem nome')}</b> <span class="sub">${dataBR(c.quando)}</span><p>${texto(c.texto)}</p>${c.anexos.length ? `<p class="sub">Anexo no Canvas: ${esc(c.anexos.join(', '))}</p>` : ''}</div>`).join('') || '<p class="sub">Nenhum comentário.</p>'}
    ${a.url ? linkFora(a.url, 'Abrir no Canvas') : ''}</div>`;
}

/* o quadro e a frase do resultado, com tudo que deixa a conta incompleta */
function notasVeredito(c, r){
  const n = notasNumero, pontos = v => `${n(v)} ${v === 1 ? 'ponto' : 'pontos'}`, falta = `${r.minimo === 1 ? 'Falta' : 'Faltam'} ${pontos(r.minimo)}`;
  const vale = l => l.reduce((s, a) => s + a.valor, 0), notas = [];
  const dispensadas = c.atividades.filter(a => a.situacao === 'dispensada' && a.valor && !a.omitida && !a.reavaliacao);
  const naoSaiu = c.comPesos ? 0 : Math.max(0, Math.round((100 - r.total - vale(dispensadas)) * 100) / 100);
  if (r.total > 100) notas.push(`O que está no Canvas soma ${n(r.total)}${c.comPesos ? '% de peso' : ' pontos'}, e não 100. Pode haver atividade que substitui outra: confira com o professor o que vale.`);
  else if (r.total && r.total < 100) notas.push(c.comPesos ? `Conta parcial: só ${n(r.total)}% do peso já tem atividade que conta pontos no Canvas.` : `Conta parcial: o Canvas tem ${n(r.total)} dos 100 pontos.`);
  if (dispensadas.length) notas.push(`${notasPlural(dispensadas.length, 'atividade dispensada', 'atividades dispensadas')}, valendo ${pontos(vale(dispensadas))}, ${dispensadas.length === 1 ? 'fica' : 'ficam'} fora desta conta.`);
  const descartam = c.grupos.filter(g => g.descarta).map(g => g.nome);
  if (descartam.length) notas.push(`Conta parcial: há descarte de notas em ${descartam.join(' e ')}, e isso não entra aqui.`);
  const perdidas = c.atividades.filter(a => a.conta && a.situacao === 'nao_entregue' && a.valor);
  if (perdidas.length) notas.push(`${notasPlural(perdidas.length, 'atividade sem nota não foi entregue', 'atividades sem nota não foram entregues')}, valendo ${pontos(vale(perdidas))}.`);
  const reavaliacoes = c.atividades.filter(a => a.reavaliacao);
  for (const a of reavaliacoes)
    notas.push(a.nota == null ? `A reavaliação${a.valor ? `, de ${pontos(a.valor)},` : ''} fica fora desta conta.` : `Reavaliação: ${n(a.nota)}${a.valor ? ` de ${n(a.valor)}` : ''}, fora desta conta.`);

  const fim = (tipo, quadro, legenda, t, ...s) => ({tipo, quadro, legenda, t, s:[...s, ...notas].filter(Boolean).join(' ')});
  const minimo = `mínimo da PUC: ${NOTAS_MINIMO} de 100`, publicadas = 'Contando só as atividades já publicadas,';
  const muda = c.comPesos && 'Uma nova atividade no mesmo grupo muda esta conta.';
  if (r.obtidos < NOTAS_MINIMO && reavaliacoes.some(a => a.nota != null))
    return fim('aviso', 'Confira no SGA', 'reavaliação lançada', 'Reavaliação lançada: confira no SGA.', `As outras atividades somam ${pontos(r.obtidos)}.`);
  if (r.estado === 'sem_pontos') return fim('aviso', 'Ainda não dá para calcular', 'nenhuma atividade conta pontos', 'Ainda não dá para calcular.', 'Nenhuma atividade deste curso conta pontos no Canvas.');
  if (r.estado === 'acima') return fim('aviso', `${n(r.obtidos)} de ${n(r.total)}`, 'Confira o que vale', `Você tem ${n(r.obtidos)} de ${n(r.total)} pontos no Canvas.`);
  if (r.estado === 'passou') return r.firme ? fim('ok', 'Nada', minimo, `Você já passou pelo Canvas, com ${pontos(r.obtidos)}.`, `O mínimo é ${NOTAS_MINIMO}.`)
    : fim('aviso', 'Nada por enquanto', 'só com o que já foi publicado', `${publicadas} você chega a ${n(r.obtidos)}.`, `O mínimo é ${NOTAS_MINIMO}.`, muda);
  if (r.estado === 'precisa') return fim('aviso', `${n(r.minimo)} de ${n(r.semNota)}`, `${n(r.pct)}% do que está sem nota`,
    `${r.firme ? 'Você' : `${publicadas} você`} precisa de pelo menos ${n(r.minimo)} dos ${n(r.semNota)} pontos ainda sem nota.`, `Assim chega a ${NOTAS_MINIMO}, o mínimo da PUC.`, muda);
  if (r.estado === 'nao_da') return fim('erro', 'Não alcança', minimo, `Pelo Canvas não dá mais para chegar a ${NOTAS_MINIMO}.`, `${falta} e ${r.semNota ? `o que está sem nota vale ${n(r.semNota)}` : 'não há mais nada sem nota'}.`);
  const semNota = r.semNota ? `Do que já foi publicado, ${pontos(r.semNota)} ainda não ${r.semNota === 1 ? 'tem' : 'têm'} nota.` : 'Tudo que foi publicado já tem nota.';
  return fim('aviso', `${r.minimo === 1 ? 'Falta' : 'Faltam'} ${n(r.minimo)}`, naoSaiu ? `${n(naoSaiu)} ainda não ${naoSaiu === 1 ? 'publicado' : 'publicados'}` : 'só com o que já foi publicado',
    naoSaiu ? `${falta}; ${n(naoSaiu)} ainda não ${naoSaiu === 1 ? 'foi publicado' : 'foram publicados'} no Canvas.`
      : r.firme ? `${falta} para chegar a ${NOTAS_MINIMO}.` : `${publicadas} ${falta[0].toLowerCase()}${falta.slice(1)} para chegar a ${NOTAS_MINIMO}.`, semNota, muda);
}

/* quanto falta para o mínimo. Com pesos, cada grupo vale o peso dele, repartido pelos pontos que já tem.
   firme: nem peso nem descarte podem mudar o que já foi somado. */
/* sobre os pontos que já têm nota. O percentual do Canvas inclui a reavaliação; só com pesos ou descarte vale o dele */
function notasPercentual(c){
  const p = c.pontos, comNota = p.distribuidos - p.semNota;
  if (c.comPesos || c.grupos.some(g => g.descarta)) return c.media;
  return comNota > 0 ? Math.round(p.obtidos / comNota * 1e4) / 100 : null;
}
function notasPrecisa(c, minimoFinal = NOTAS_MINIMO){
  const limpo = v => Math.round(v * 1e6) / 1e6, paraCima = v => Math.ceil(limpo(v * 100)) / 100;
  const partes = c.comPesos ? c.grupos.filter(g => g.pontos.distribuidos > 0).map(g => [g.pontos, g.peso / g.pontos.distribuidos]) : [[c.pontos, 1]];
  const soma = k => limpo(partes.reduce((s, [p, f]) => s + p[k] * f, 0));
  const obtidos = soma('obtidos'), semNota = soma('semNota'), total = soma('distribuidos'), falta = limpo(Math.max(0, minimoFinal - obtidos));
  const firme = !c.comPesos && !c.grupos.some(g => g.descarta), parcial = total !== 100 || !firme;
  return {obtidos, semNota, total, minimo:paraCima(falta), pct:semNota ? paraCima(falta / semNota * 100) : null, firme, parcial,
    estado:!total ? 'sem_pontos' : total > 100 ? 'acima' : !falta ? 'passou' : falta <= semNota ? 'precisa' : parcial ? 'incompleto' : 'nao_da'};
}
function notasAtraso(min){
  if (!min) return '';
  return min < 60 ? `${min} min` : min < 1440 ? `${Math.floor(min / 60)}h` : notasPlural(Math.floor(min / 1440), 'dia', 'dias');
}
if (typeof module !== 'undefined') module.exports = {notasMaterias, notasPrecisa, notasPercentual, notasAtraso, notasVeredito};
