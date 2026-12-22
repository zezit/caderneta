# Como funciona por dentro

```mermaid
flowchart LR
  SGA & Canvas -->|navegador, só leitura| coletar
  coletar -->|cópia bruta| data[(data/)]
  data --> montar
  montar -->|JSON| servidor[servidor local]
  servidor --> telas
```

1. **Coletar** (`puc/collect/`, `coletar` de cada integração) abre as páginas com o seu login e guarda uma cópia. É a única parte que usa a rede.
2. **Montar** (`puc/parsers/`, `puc/build.py`, `montar` de cada integração) transforma a cópia em dados. São funções puras: sem rede e sem relógio.
3. **Mostrar** (`puc/server.py`, `web/`) entrega tudo em `127.0.0.1`. O que depende de hoje, como "vence em 3 dias", é calculado na tela.

A separação é o que permite remontar os dados sem ir à internet (`make rebuild`), testar com cópias inventadas e garantir que a mesma cópia dê o mesmo resultado (`make check`).

## Escolhas

| Escolha | Motivo |
|---|---|
| Python com biblioteca padrão no servidor | Um usuário, uma máquina. Não há o que um framework resolva aqui. |
| JavaScript puro, sem compilação | Abrir o arquivo e editar basta. |
| Playwright para o SGA | As páginas são montadas no servidor e o login não tem API. |
| Uma fonte e uma tela por arquivo | Uma página que muda quebra uma tela, não o app. |
| Última cópia boa | Erro ou leitura vazia nunca apaga o que você já tinha. |

## Onde fica cada coisa

| Pasta | Conteúdo |
|---|---|
| `puc/collect/` | navegador, sessão e rede |
| `puc/parsers/` | arquivos e páginas do SGA e da coordenação |
| `puc/integracoes/` | uma fonte por arquivo: `coletar`, `montar`, `novidades` |
| `web/telas/` | uma tela por arquivo |
| `web/regras.js` | choques de horário, deslocamento e combinações de grade |
| `config/` | apelidos e cores de matérias, ajustes padrão |
| `scripts/exemplo.py`, `scripts/demo/` | a demonstração, com dados inventados |
| `Dockerfile`, `docker/` | a imagem, com a tela virtual do login do Canvas |
| `tests/amostras/` | cópias brutas inventadas |
| `data/`, `.env` | seus dados e seu login, fora do git |

`docs/contexto/` guarda o que foi aprendido sobre cada sistema: [SGA](contexto/sga.md), [Canvas](contexto/canvas.md), [leitura determinística](contexto/determinismo.md), [decisões](contexto/decisoes.md) e [como criar uma tela](contexto/integracoes.md).

## Testes

```bash
make test    # Python e JavaScript
make telas   # abre cada tela num navegador: claro, escuro e celular
```

No GitHub, os dois rodam a cada mudança, junto com a montagem da imagem do Docker (`.github/workflows/ci.yml`). Nenhum acessa o SGA ou o Canvas. `make check` compara duas montagens dos **seus** dados, então só roda na sua máquina.

## Demonstração, Docker e versões

- **Demonstração:** `scripts/exemplo.py PASTA` gera um site só de arquivos. As telas são as mesmas; `scripts/demo/demo.js` responde no lugar do servidor e para o relógio no dia dos dados. Vai para o GitHub Pages a cada mudança na `main`.
- **Docker:** o contêiner não tem tela, e o login do Canvas precisa de uma. `docker/entrar.sh` sobe uma tela virtual e a mostra em `localhost:6080`. `CADERNETA_PASTA`, `CADERNETA_ENDERECO` e `CADERNETA_JANELA` dizem ao app onde guardar, onde atender e onde está a janela.
- **Versão nova:** mude `version` no `pyproject.toml` e o `CHANGELOG.md` e envie a tag `vX.Y.Z`. O GitHub testa, monta a imagem para Intel e ARM, publica em `ghcr.io/zezit/caderneta` e cria a versão.
