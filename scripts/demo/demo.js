/* Só na demonstração, antes dos scripts do app: responde no lugar do servidor e para o relógio no dia dos dados inventados. */
(() => {
  const Real = Date, AGORA = new Real(2026, 11, 21, 20, 30).getTime(), pedir = globalThis.fetch.bind(globalThis);
  globalThis.Date = class extends Real {
    constructor(...a) { if (a.length) super(...a); else super(AGORA); }
    static now() { return AGORA; }
  };
  const TEXTO = 'Esta é a demonstração, com dados inventados: nada é buscado, baixado nem enviado.';
  let tarefa = '';
  globalThis.fetch = async (rota, opcoes) => {
    if (!String(rota).startsWith('/api/')) return pedir(rota, opcoes);
    if (opcoes?.method === 'POST') { tarefa = rota.slice(5); return new Response(null, { status: 202 }); }
    const r = await pedir(`${rota.slice(1)}.json`);
    if (rota !== '/api/status' || !tarefa) return r;
    return Response.json({ ...await r.json(), tarefa, erro: TEXTO });
  };
  addEventListener('click', e => {                              /* os endereços do Canvas são inventados */
    if (!e.target.closest?.('a[href*="instructure.com"]')) return;
    e.preventDefault();
    document.querySelector('.demo span').textContent = 'Este link abriria o Canvas. Aqui os dados são inventados.';
  }, true);
})();
