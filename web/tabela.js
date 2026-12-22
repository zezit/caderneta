/* Filtro, pesquisa e ordenação das tabelas. Sem tela: usado pelo navegador e pelos testes. */
const Tabela = (() => {
  const norm = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const valores = (col, linha) => [].concat(col.valor(linha)).map(String);
  const numero = s => /^-?\d+([.,]\d+)?$/.test(s) ? +String(s).replace(',', '.') : null;
  /* "8.25" vem antes de "8.5": localeCompare compararia 25 com 5 */
  const comparar = (a, b) => numero(a) !== null && numero(b) !== null ? numero(a) - numero(b) : String(a).localeCompare(String(b), 'pt-BR', { numeric: true });

  function passa(col, linha, f) {
    if (!f) return true;
    const v = valores(col, linha);
    if (f.marcados?.length && !v.some(x => f.marcados.includes(x))) return false;
    return !f.texto || v.some(x => norm(x).includes(norm(f.texto)));
  }
  const filtrar = (colunas, linhas, estado, menos) =>
    linhas.filter(l => colunas.every(c => c.id === menos || passa(c, l, estado.filtros[c.id])));

  function aplicar(colunas, linhas, estado) {
    const r = filtrar(colunas, linhas, estado);
    const col = estado.ordem && colunas.find(c => c.id === estado.ordem.col);
    if (!col) return r;
    const chave = l => col.ordem ? col.ordem(l) : valores(col, l).join(' ');
    return r.sort((a, b) => comparar(chave(a), chave(b)) * estado.ordem.dir);
  }
  /* valores que a coluna oferece, contados sobre o que os filtros das outras colunas deixam passar */
  function opcoes(colunas, id, linhas, estado) {
    const col = colunas.find(c => c.id === id), n = new Map();
    for (const l of filtrar(colunas, linhas, estado, id)) for (const v of new Set(valores(col, l))) n.set(v, (n.get(v) || 0) + 1);
    for (const v of estado.filtros[id]?.marcados ?? []) if (!n.has(v)) n.set(v, 0);
    return [...n].sort((a, b) => col.ordemValor ? col.ordemValor(a[0]) - col.ordemValor(b[0]) : comparar(a[0], b[0]));
  }
  return { aplicar, opcoes, norm };
})();
if (typeof module !== 'undefined') module.exports = Tabela;
