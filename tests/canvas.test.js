/* O leitor do Canvas roda dentro do navegador: aqui, com um fetch falso. */
const test = require('node:test');
const assert = require('node:assert');
const { execFileSync } = require('node:child_process');
const fonte = execFileSync('uv', ['run', 'python', '-c', 'from puc.collect.canvas import _BUSCAR; print(_BUSCAR)'], { cwd: `${__dirname}/..`, encoding: 'utf8' });
const resposta = (status, corpo, proxima) => { const r = { ok: status === 200, status, text: async () => typeof corpo === 'string' ? corpo : JSON.stringify(corpo), clone: () => r, headers: { get: () => proxima ? `<${proxima}>; rel="next"` : null } }; return r; };

async function buscar(rotas, caminhos) {
  const pedidos = [], espera = (f) => f();
  const fetch = async (url, o) => { pedidos.push([url, o?.method]); const r = rotas[url]; return Array.isArray(r) ? r.shift() ?? r.ultima : r; };
  const f = new Function('fetch', 'setTimeout', `return (${fonte})`)(fetch, espera);
  return { r: await f({ caminhos, token: '' }), pedidos };
}

test('junta as páginas, na ordem, só com GET', async () => {
  const { r, pedidos } = await buscar({ '/api/v1/a': resposta(200, 'while(1);[1,2]', '/p2'), '/p2': resposta(200, [3]) }, ['/a']);
  assert.deepEqual(r['/a'], { status: 200, corpo: [1, 2, 3] });
  assert.ok(pedidos.every(p => p[1] === undefined));
});

test('negada na primeira página é item fechado; no meio é erro', async () => {
  const { r } = await buscar({ '/api/v1/a': resposta(403, 'no'), '/api/v1/b': resposta(200, [1], '/p2'), '/p2': resposta(403, 'no') }, ['/a', '/b']);
  assert.deepEqual([r['/a'].status, r['/b'].status], [403, 502]);
});

test('excesso de pedidos tenta de novo e, se persistir, não passa por item fechado', async () => {
  const cheio = () => resposta(403, '403 Forbidden (Rate Limit Exceeded)');
  const { r } = await buscar({ '/api/v1/a': [cheio(), resposta(200, [1])], '/api/v1/b': [cheio(), cheio(), cheio()] }, ['/a', '/b']);
  assert.deepEqual([r['/a'].status, r['/b'].status], [200, 429]);
});
