# Integrações e telas

Uma fonte nova são estes arquivos. Nenhum arquivo comum precisa mudar.

```
puc/integracoes/<nome>.py     coleta e montagem
web/telas/<nome>.js           tela (e .css, se precisar; prefixe as classes com o nome)
tests/amostras/<nome>.json    cópia bruta inventada
tests/test_<nome>.py          o que a montagem garante
```

## Python

```python
from ..texto import curso, data_local, sem_html
SISTEMA, TITULO, ORIGEM = "canvas", "Avisos e mensagens", "Canvas, avisos dos cursos"

def coletar(canvas):
    cursos = canvas.cursos()                       # espaços ativos, já com notas, período e professores
    r = canvas.lote(f"/courses/{c['id']}/quizzes?per_page=100" for c in cursos)   # {caminho: corpo ou None}
    return {"cursos": cursos, "respostas": r}

def montar(bruto): ...                             # pura
def novidades(resultado): ...                      # opcional e pura: {chave: {tipo, titulo, curso, detalhe, tela, item}}
```

- `lote` só faz GET, junta todas as páginas e devolve `None` para 403/404 (e 401, se a sessão ainda vale).
- Para o SGA, `coletar(sga)` recebe o cliente de `puc/collect/sga.py`; `sga.html(caminho)` abre uma página e devolve o HTML.
- Listas saem ordenadas por algo estável (data e depois id).
- "Atrasado" ou "faltam 3 dias" depende do relógio: calcule na tela.

### Novidades

A cada atualização `puc/modulos.py` compara a cópia nova com tudo que o app já viu (`puc/novidades.py`) e guarda em `data/novidades.json`, no máximo 300.

- É novidade a chave que não existia ou o `detalhe` (texto) diferente. O que sumiu não é. Primeira leitura, leitura vazia e leitura com erro não geram nada.
- As duas cópias passam pelo mesmo `montar`: mudar o código não cria novidade.
- Se o `detalhe` é a data da última mensagem, ponha `"avanca": True`: só conta quando a data vai para a frente.
- `item` é o que o `abrirItem` da tela recebe. Tipo novo precisa de nome em `NOVIDADES_TIPOS` (`web/telas/novidades.js`).
- A mesma coisa sai por uma integração só. Título de prova, evento e teste sem tarefa: Provas. As outras tarefas: Hoje. Fórum: só resposta, por Avisos.
- Material fechado conta quando abrir. A mensagem da própria pessoa não conta. `arquivo` (cursos anteriores) não declara.

## Tela

```js
registrarTela({
  id: 'avisos', nome: 'Avisos', grupo: 'Dia a dia', ordem: 20, icone: '<path d="..."/>', modulo: 'avisos',
  estado: {aberto: null},
  desenhar(dados, estado) { return [acoesDoTopo, corpo]; },          // textos HTML
  acoes: {abrir(el, estado, dados) { estado.aberto = el.dataset.id; }}   // <button data-acao="abrir" data-id="...">
});
```

- Todas as telas rodam no mesmo escopo: comece todo nome global pelo id da tela (`avisosFiltrar`, `AVISOS_TIPOS`). Um teste confere.
- Grupos: `Dia a dia`, `Matrícula`, `Curso`, `App`.
- A tela é redesenhada depois de cada ação. `data-acao` vale para botão, caixa de marcar e campo de texto (dê um `id` ao campo para manter o foco).
- Peças de `app.js`: `esc`, `ic`, `bloco({tipo, t, s})` (`ok`, `aviso`, `erro`), `vazio(titulo, texto)`, `barra(v, max)`, `paginaSegura(html)`, `linkFora(url, texto)`.
- Tabela: `tabela(nome, colunas, linhas, vazio)` devolve `{total, html}`. Coluna: `{id, nome, largura, valor(l), celula(l), ordem?(l), ordemValor?(v), classe?, fixa?}`. `valor` alimenta filtro e pesquisa.
- De `modulos.js`: `diasAte(iso)`, `emDias(n)`, `dataBR(iso, comHora)`.
- Classes prontas em `styles.css`: `.caixa` com `.topo`, `.numeros`, `.lista` e `.item`, `.tag` (`ok`, `warn`, `bad`), `.duas`, `.seg`, `.btn`, `.sub`.
- Arquivo do Canvas: `ARQUIVOS[id]` existe se já foi baixado; `iniciar('baixar', {ids})` baixa e `/api/arquivo/ID` abre.
- Busca geral (`web/busca.js`): `buscar(dados)` devolve `[{titulo, detalhe, texto, quando, item}]`; `texto` só é pesquisado, e `quando` (ISO, opcional) desempata. Roda uma vez por carga.
- `abrirItem(item, estado, dados)` prepara o estado para o item aparecer (aba, grupo aberto, filtro limpo) e devolve o seletor dele dentro da tela, para rolar até lá e dar foco. Se o item não existe mais, não devolve nada. De outra tela, chame `abrirNaTela(id, item)`.
- Raros: `tambem` (segunda fonte da mesma tela, como as faltas em Notas; chega como último argumento de `desenhar` e `abrirItem`), `rota` (dados fora de `/api/modulo/`), `contagem(dados)` (número no menu) e `atualizou(dados, terminou)`.
- Conta que valha teste vai numa função pura no fim do arquivo, exportada com `if (typeof module !== 'undefined') module.exports = {...}`. Nesse caso, no topo: `if (typeof registrarTela === 'undefined') globalThis.registrarTela = () => {};`
