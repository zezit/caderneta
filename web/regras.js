/* Regras de matrícula, sem tela. Usado pelo navegador e pelos testes. */
function criarRegras(D) {
  const DIAS = [['seg','Seg'],['ter','Ter'],['qua','Qua'],['qui','Qui'],['sex','Sex'],['sab','Sáb']];
  const MAT = Object.fromEntries(D.materias.map(m => [m.id, m]));
  const turmas = D.turmas.map(t => ({ ...t, key: `${t.m}|${t.turma}|${t.curso}` }));
  const PORKEY = Object.fromEntries(turmas.map(t => [t.key, t]));
  const porVaga = D.optativasHoras.porVaga ?? 80;
  const campusBase = D.perfil?.campus, turno = D.perfil?.turno;
  /* horários da grade semanal do SGA */
  const AULAS = ['07:00','07:50','08:50','09:40','10:40','11:30','12:20','13:30','14:20','15:20','16:10','17:10','18:00','19:00','19:50','20:50','21:40'];
  const BLOCOS = [['manha','Manhã'],['tarde','Tarde'],['noite','Noite']];
  const blocoDe = h => h < '13:00' ? 'manha' : h < '19:00' ? 'tarde' : 'noite';
  const minutos = h => +h.slice(0,2) * 60 + +h.slice(3);
  const todos = BLOCOS.map(b => b[0]);
  const dispPadrao = () => [...({NOITE:['tarde','noite'], MANHA:['manha'], TARDE:['tarde']}[turno] ?? todos)];
  const principal = {NOITE:['noite'], MANHA:['manha'], TARDE:['tarde']}[turno] ?? todos;
  /* quem é da noite costuma chegar só para o horário das 17:10, não para a tarde toda */
  const desde17Padrao = () => turno === 'NOITE';
  const disp = e => e.disp ?? dispPadrao();
  const desde17 = e => e.desde17 ?? desde17Padrao();
  const permite = (h, e) => disp(e).includes(blocoDe(h)) && !(desde17(e) && blocoDe(h) === 'tarde' && h < '17:10');
  const chaveDe = e => [...disp(e)].sort().join() + desde17(e);
  const total = D.materias.reduce((s, m) => s + m.horas, 0);
  /* mais que isso não cabe em dois semestres: não há combinação para listar nem formatura para prometer */
  const horasOptativas = Math.max(0, D.optativasHoras.total - D.optativasHoras.feitas);
  const longe = D.materias.length > 12 || total + horasOptativas > 2 * D.limiteHoras;
  const cabeEmUm = total + horasOptativas <= D.limiteHoras;

  const horario = t => !t.slots.length ? 'Sem horário publicado' : DIAS.map(([d, n]) => { const h = t.slots.filter(s => s[0] === d).map(s => s[1]); return h.length ? `${n} ${h[0]}` : null; }).filter(Boolean).join(', ');
  const foraDoTurno = t => t.slots.some(s => !principal.includes(blocoDe(s[1])));
  const podeHorario = (t, e) => t.slots.every(s => s[0] !== 'sab' && permite(s[1], e));
  const podeEscolher = podeHorario;

  /* Choque: aulas que começam com menos de 50 min de diferença.
     Campi diferentes no mesmo dia: pelo menos um horário duplo livre (100 min) no meio. */
  function problema(a, b) {
    let perto = false;
    for (const [d, h] of a.slots) for (const [d2, h2] of b.slots) if (d === d2) {
      const distancia = Math.abs(minutos(h) - minutos(h2));
      if (distancia < 50) return 'choque';
      if (distancia - 50 < 100) perto = true;
    }
    return perto && a.campus !== b.campus ? 'deslocamento' : null;
  }
  const peso = g => [g.filter(t => t.campus !== campusBase).length, g.filter(t => t.etapa === 2).length, g.filter(foraDoTurno).length];
  const preferir = (a, b) => { const x = peso(a), y = peso(b); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; };
  const valida = p => p && PORKEY[p.key];
  const doSem = (e, sem, fora) => Object.entries(e.plano).filter(([m, p]) => p.sem === sem && m !== fora && valida(p)).map(([, p]) => PORKEY[p.key]);
  function problemas(e, sem) {
    const l = doSem(e, sem), r = [];
    l.forEach((a, i) => l.slice(i + 1).forEach(b => { const p = problema(a, b); if (p) r.push([a, b, p]); }));
    return r;
  }
  const obrigatorias = (e, sem) => Object.entries(e.plano).filter(([m, p]) => p.sem === sem && MAT[m] && valida(p)).reduce((s, [m]) => s + MAT[m].horas, 0);
  const eletiva = nome => (D.optativas ?? []).find(o => o.nome === nome);
  const cargaDe = nome => eletiva(nome)?.horas ?? porVaga;          /* sem carga publicada, vale uma vaga */
  const escolhidas = e => e.opts.reduce((s, o) => s + cargaDe(o), 0);
  const faltamOptativas = e => Math.max(0, horasOptativas - escolhidas(e));
  const livre = (e, sem) => Math.max(0, D.limiteHoras - obrigatorias(e, sem));
  /* as optativas escolhidas ficam em 2027/1 até onde couber; o resto passa para o semestre seguinte */
  const optativasDe = (e, sem) => {
    if (longe) return sem === 1 ? e.opts : [];
    let h = 0;
    const primeiro = e.opts.filter(o => h + cargaDe(o) <= livre(e, 1) && (h += cargaDe(o)));
    return sem === 1 ? primeiro : e.opts.filter(o => !primeiro.includes(o));
  };
  const horasDasOptativas = (e, sem) => optativasDe(e, sem).reduce((s, o) => s + cargaDe(o), 0);
  const horas = (e, sem) => obrigatorias(e, sem) + horasDasOptativas(e, sem);

  /* optativas presenciais: a primeira turma que cabe; se nenhuma, a primeira e o choque */
  function optativasNaGrade(e, sem = 1) {
    const postas = doSem(e, sem), r = [];
    for (const nome of optativasDe(e, sem)) {
      const turmasDela = (eletiva(nome)?.turmas ?? []).filter(t => t.slots.length).map(t => ({ ...t, m: `opt:${nome}`, campus: campusBase }));
      if (!turmasDela.length) continue;
      const livreDe = t => !postas.some(x => problema(t, x));
      const t = turmasDela.find(x => podeHorario(x, e) && livreDe(x)) ?? turmasDela.find(livreDe) ?? turmasDela[0];
      r.push({ nome, turma: t, conflito: postas.find(x => problema(t, x)) ?? null });
      postas.push(t);
    }
    return r;
  }

  /* turmas de uma matéria, juntando as de mesmo campus e horário */
  function opcoes(m, e, comMeias = false) {
    const g = new Map();
    turmas.filter(t => t.m === m && podeHorario(t, e) && (comMeias || !t.meia))
      .sort((a, b) => a.etapa - b.etapa || a.turma.localeCompare(b.turma))
      .forEach(t => { const k = t.campus + JSON.stringify(t.slots); if (!g.has(k)) g.set(k, { ...t, iguais: [] }); else g.get(k).iguais.push(t); });
    return [...g.values()];
  }
  const custo = t => (t.campus !== campusBase ? 10000 : 0) + (t.etapa === 2 ? 100 : 0) + (foraDoTurno(t) ? 1 : 0);
  const porCusto = (id, e) => opcoes(id, e).sort((a, b) => custo(a) - custo(b));
  const poucasPrimeiro = listas => [...listas].sort((a, b) => a.length - b.length);
  const encaixa = (o, postas) => !postas.some(x => problema(o, x));
  const horasDe = ids => ids.reduce((s, id) => s + MAT[id].horas, 0);
  /* a melhor combinação sem listar todas: corta o ramo que já não melhora, e `passos` limita o pior caso */
  function melhorDe(listas, passos) {
    let achado = null, menor = Infinity;
    const atual = [];
    (function ir(i, c) {
      if (passos-- <= 0 || c >= menor) return;
      if (i === listas.length) { achado = atual.slice(); menor = c; return; }
      for (const o of listas[i]) if (encaixa(o, atual)) { atual.push(o); ir(i + 1, c + custo(o)); atual.pop(); }
    })(0, 0);
    return achado;
  }
  const semestreUnico = (ids, e) => {
    if (ids.length > 12 || horasDe(ids) > D.limiteHoras) return null;
    const listas = poucasPrimeiro(ids.map(id => porCusto(id, e)));
    return listas.some(l => !l.length) ? null : listas;
  };
  function resolver(ids, e, limite = 5000) {
    const listas = semestreUnico(ids, e);
    if (!listas) return [];
    const res = [];
    let passos = 300000;
    (function ir(i, atual) {
      if (res.length >= limite || passos-- <= 0) return;
      if (i === listas.length) { res.push(atual.slice()); return; }
      for (const o of listas[i]) if (encaixa(o, atual)) { atual.push(o); ir(i + 1, atual); atual.pop(); }
    })(0, []);
    res.sort(preferir);
    if (res.length >= limite || passos < 0) {          /* lista cortada: a melhor é buscada à parte */
      const melhor = melhorDe(listas, 300000);
      if (melhor && (!res.length || preferir(melhor, res[0]) < 0)) res.unshift(melhor);
    }
    return res;
  }
  const cache = {};
  function divisoes(e) {
    if (longe) return [];
    const chave = chaveDe(e);
    if (cache[chave]) return cache[chave];
    const ids = D.materias.map(m => m.id), listas = ids.map(id => porCusto(id, e));
    if (ids.length < 2 || listas.some(l => !l.length)) return cache[chave] = [];
    const cheio = (1 << ids.length) - 1, achado = [[]];
    for (let mask = 1; mask < cheio; mask++) {
      const bits = ids.map((_, i) => i).filter(i => mask >> i & 1);
      /* se um pedaço já não encaixa, o conjunto maior também não */
      const inviavel = horasDe(bits.map(i => ids[i])) > D.limiteHoras || bits.some(i => achado[mask ^ (1 << i)] === false);
      achado[mask] = !inviavel && (melhorDe(poucasPrimeiro(bits.map(i => listas[i])), 2000) || false);
    }
    const r = [];
    for (let mask = 1; mask < cheio; mask++) if (achado[mask] && achado[cheio ^ mask]) r.push([achado[mask], achado[cheio ^ mask]]);
    const custoDe = ([a, b]) => [...a, ...b].filter(t => t.campus !== campusBase).length * 10 + Math.abs(a.length - b.length);
    return cache[chave] = r.sort((x, y) => custoDe(x) - custoDe(y));
  }
  const planoDe = grupos => Object.fromEntries(grupos.flatMap((g, s) => g.map(t => [t.m, { sem: s + 1, key: t.key }])));
  /* quando não dá para fechar tudo: o que couber no próximo semestre, das matérias mais atrasadas às mais novas */
  function proximoSemestre(e) {
    const postas = [];
    let h = escolhidas(e);
    D.materias.map(m => [m, opcoes(m.id, e)]).filter(x => x[1].length)
      .sort(([a, x], [b, y]) => a.periodo - b.periodo || x.length - y.length)
      .forEach(([m, ops]) => {
        if (h + m.horas > D.limiteHoras) return;
        const o = ops.sort((a, b) => preferir([a], [b])).find(o => !postas.some(x => problema(o, x)));
        if (o) { postas.push(o); h += m.horas; }
      });
    return planoDe([postas]);
  }
  function sugestao(e) {
    if (!D.materias.length) return {};
    const listas = semestreUnico(D.materias.map(m => m.id), e);
    const um = listas && melhorDe(listas, 300000);
    if (um) return planoDe([um]);
    const dois = divisoes(e)[0];
    return dois ? planoDe(dois) : proximoSemestre(e);
  }
  const lista = nomes => nomes.join(', ');
  function veredito(e) {
    const faltam = D.materias.filter(m => !valida(e.plano[m.id]));
    const ps = [...problemas(e, 1), ...problemas(e, 2)];
    if (ps.length) { const [a, b, p] = ps[0]; return { tipo: 'erro', t: `${MAT[a.m].curto} e ${MAT[b.m].curto} ${p === 'choque' ? 'caem no mesmo horário' : 'ficam em campi diferentes sem tempo de ir'}.`, s: 'Clique em um dos blocos e escolha outra turma.' }; }
    const postas = Object.entries(e.plano).filter(([m, p]) => MAT[m] && valida(p)).map(([, p]) => PORKEY[p.key]);
    const eletivas = optativasNaGrade(e);
    const bate = eletivas.find(o => o.conflito);
    if (bate) return { tipo: 'erro', t: `${bate.nome} e ${MAT[bate.conflito.m]?.curto ?? bate.conflito.m.slice(4)} caem no mesmo horário.`, s: 'Troque a optativa ou a turma da matéria.' };
    const fora = [...postas, ...eletivas.map(o => o.turma)].find(t => t.slots.some(s => !permite(s[1], e)));
    if (fora) return { tipo: 'erro', t: `${MAT[fora.m]?.curto ?? fora.m.slice(4)} tem aula fora dos seus horários.`, s: 'Marque esse período em "Quando posso ter aula" ou troque a turma.' };
    const noSabado = postas.find(t => t.slots.some(s => s[0] === 'sab'));
    if (noSabado) return { tipo: 'aviso', t: `${MAT[noSabado.m].curto} tem aula no sábado.`, s: 'Troque a turma: a grade só considera aulas de segunda a sexta.' };
    const semTurma = faltam.filter(m => !turmas.some(t => t.m === m.id));
    if (!longe && faltam.length) return { tipo: 'aviso', t: faltam.length === 1 ? `Falta só ${faltam[0].curto} na grade.` : `Faltam ${faltam.length} matérias na grade.`,
      s: semTurma.length === faltam.length ? `${lista(semTurma.map(m => m.curto))} não tem turma ofertada neste semestre.` : lista(faltam.map(m => m.curto)) + '.' };
    const cheio = [1, 2].find(sem => horas(e, sem) > D.limiteHoras);
    if (cheio) return { tipo: 'erro', t: `${D.datas.semestres[cheio - 1]} passa do limite de horas.`, s: `${horas(e, cheio)}h de ${D.limiteHoras}h permitidas.` };
    const meia = postas.find(t => t.meia);
    if (meia) return { tipo: 'aviso', t: `${MAT[meia.m].curto} está numa turma com metade das aulas.`, s: 'Confirme com a coordenação antes de contar com ela, ou troque a turma.' };
    const semHorario = postas.find(t => !t.slots.length);
    if (semHorario) return { tipo: 'aviso', t: `${MAT[semHorario.m].curto} não tem horário publicado no SGA.`, s: 'Confirme como são as aulas antes de contar com ela.' };
    const faltaOpt = faltamOptativas(e);
    /* o que ainda falta escolher precisa de vaga inteira: horas picadas nos dois semestres não se somam */
    const vagasEm = sem => Math.floor(Math.max(0, D.limiteHoras - horas(e, sem)) / porVaga);
    const aEscolher = Math.ceil(faltaOpt / porVaga);
    if (longe) {
      const k = D.materias.length - faltam.length;
      if (!k && !e.opts.length) return { tipo: 'aviso', t: 'Escolha o que cursar no semestre.', s: 'Use "Sugerir grade", clique em uma matéria ou escolha optativas.' };
      return { tipo: 'ok', t: `Grade de ${D.datas.semestres[0]} sem choques: ${k} ${k === 1 ? 'matéria' : 'matérias'}, ${horas(e, 1)}h.`, s: `Depois deste semestre ainda faltam ${faltam.length} matérias e ${faltaOpt}h de optativas.` };
    }
    const resto = [];
    if (faltaOpt > 0) resto.push(`escolha ${faltaOpt}h de optativas`);
    const acg = D.horasComplementares.exigidas - (D.horasComplementares.feitas || 0);
    if (acg > 0) resto.push(`registre ${acg}h de atividades complementares`);
    const s = resto.length ? resto.join(' e ') + '.' : 'Nada mais pendente.';
    const frase = s[0].toUpperCase() + s.slice(1);
    if (!D.materias.length && !horasOptativas) return { tipo: 'ok', t: 'Não há nada para matricular: o que falta já está em curso.', s: frase };
    const depois = Object.entries(e.plano).some(([m, p]) => MAT[m] && p.sem === 2 && valida(p)) || horasDasOptativas(e, 2) > 0 || aEscolher > vagasEm(1);
    if (depois && aEscolher > vagasEm(1) + vagasEm(2)) return { tipo: 'aviso', t: 'As optativas não cabem em dois semestres com esta grade.', s: frase };
    return { tipo: 'ok', t: `Com esta grade, você se forma em ${D.datas.formatura[depois ? 1 : 0]}.`, s: frase };
  }
  return { optativasDe, eletiva, DIAS, AULAS, BLOCOS, blocoDe, minutos, dispPadrao, desde17Padrao, permite, horasOptativas, cargaDe, escolhidas, faltamOptativas, optativasNaGrade, encaixa: (t, postas) => !postas.some(x => problema(t, x)), longe, total, cabeEmUm, campusBase, MAT, turmas, PORKEY, horario, problema, podeEscolher, doSem, horas, opcoes, resolver, divisoes, planoDe, sugestao, veredito };
}
if (typeof module !== 'undefined') module.exports = criarRegras;
