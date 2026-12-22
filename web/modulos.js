/* Registro das telas de web/telas. Cada tela chama registrarTela({...}) e usa as peças de app.js ao desenhar.
   id, nome, grupo, ordem, icone (conteúdo do <svg>), modulo (nome em /api/modulo/...), estado,
   desenhar(dados, estado) -> [ações do topo, corpo]   acoes: {nome(elemento, estado, dados)} chamadas por data-acao="nome"
   Opcionais: tambem (um segundo módulo, de outra fonte: chega como último argumento de desenhar e abrirItem, nulo se faltar; se faltar o
   primeiro, dados é que vem nulo), rota (se os dados não vêm de /api/modulo/<modulo>), contagem(dados) -> número ao lado do nome no menu,
   atualizou(dados, terminou) depois de cada carga de uma tela com contagem (terminou = acabou uma atualização),
   abrirItem(item, estado, dados) -> prepara a tela para mostrar o item e devolve o seletor dele. */
const TELAS = [], MODULOS = {};
const registrarTela = t => TELAS.push({ estado: {}, acoes: {}, ordem: 50, ...t, inicial: JSON.stringify(t.estado ?? {}) });
/* outra conta: nada do que estava na tela pode continuar nela */
const esquecerTelas = () => {
  for (const nome in MODULOS) delete MODULOS[nome];
  for (const t of TELAS) { for (const k in t.estado) delete t.estado[k]; Object.assign(t.estado, JSON.parse(t.inicial)); }
};
/* "22/12/2026 00:45" -> dias inteiros desde então */
const idadeEmDias = (quando, agora) => { const m = /^(\d\d)\/(\d\d)\/(\d{4})/.exec(quando ?? ''); return m ? -diasAte(`${m[3]}-${m[2]}-${m[1]}`, agora) : null; };

/* 0 = hoje, 1 = amanhã, -1 = ontem; pelo dia do calendário, não por 24 horas */
const diasAte = (iso, agora = new Date()) => {
  const [a, m, d] = iso.slice(0, 10).split('-').map(Number);
  return Math.round((Date.UTC(a, m - 1, d) - Date.UTC(agora.getFullYear(), agora.getMonth(), agora.getDate())) / 864e5);
};
const emDias = n => n === 0 ? 'hoje' : n === 1 ? 'amanhã' : n === -1 ? 'ontem' : n > 0 ? `em ${n} dias` : `há ${-n} dias`;
/* "2026-12-21T23:59" -> "21/12/2026 23:59" */
const dataBR = (iso, hora = true) => !iso ? '' : iso.slice(0, 10).split('-').reverse().join('/') + (hora && iso.length > 10 ? ' ' + iso.slice(11, 16) : '');
if (typeof module !== 'undefined') module.exports = { diasAte, emDias, dataBR, idadeEmDias, registrarTela, esquecerTelas, TELAS, MODULOS };
