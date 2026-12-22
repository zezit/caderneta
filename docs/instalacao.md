# Instalação, passo a passo

Só quer ver como é? A [demonstração](https://zezit.github.io/caderneta/) abre no navegador, com dados inventados.

Para usar com os seus dados há dois caminhos. **Com Docker** é o mais simples e serve para qualquer sistema. **Sem Docker** é para quem já programa ou vai mexer no código.

## Com Docker

1. Instale e abra o [Docker Desktop](https://docs.docker.com/get-started/get-docker/) (no Linux, basta o Docker).
2. Abra um terminal (no Windows, o PowerShell) e cole:
   ```bash
   docker run -d --name caderneta -p 127.0.0.1:8765:8765 -p 127.0.0.1:6080:6080 -v caderneta:/dados ghcr.io/zezit/caderneta
   ```
   O primeiro uso baixa a imagem, que tem um navegador dentro e passa de 1 GB.
3. Abra <http://localhost:8765> e siga para [Entrar no SGA e no Canvas](#entrar-no-sga-e-no-canvas).

| Para | Comando |
|---|---|
| Parar | `docker stop caderneta` |
| Abrir de novo | `docker start caderneta` |
| Atualizar o app | `docker rm -f caderneta`, `docker pull ghcr.io/zezit/caderneta` e o comando do passo 2. Seus dados ficam. |
| Ver o que aconteceu | `docker logs caderneta` |
| **Apagar tudo, inclusive a senha** | `docker rm -f caderneta` e `docker volume rm caderneta` |

Dados e login ficam no volume `caderneta`, só neste computador. As portas atendem apenas `localhost`; mantenha o `127.0.0.1:` do comando.

Baixou o repositório? `docker compose up` faz o mesmo. Para montar a imagem a partir do código, `docker compose up --build`.

## Sem Docker

### O que você precisa

- **[uv](https://docs.astral.sh/uv/getting-started/installation/)**, que instala o Python e as dependências:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- **git**, para baixar o código.
- **Tela gráfica**: o login do Canvas abre uma janela de navegador.
- Node.js só se você for rodar os testes.

| Sistema | Situação |
|---|---|
| Linux e Windows com WSL 2 | É onde o app foi feito e testado. |
| macOS | Deve funcionar. Ainda não foi testado. |
| Windows sem WSL | Não foi testado. Prefira o Docker ou o [WSL](https://learn.microsoft.com/pt-br/windows/wsl/install). |

### Baixar e instalar

```bash
git clone https://github.com/zezit/caderneta.git
cd caderneta
make install
```

Sem `make`, os mesmos passos:

```bash
uv sync
uv run playwright install chromium
```

No Linux, se o navegador reclamar de bibliotecas que faltam:

```bash
uv run playwright install --with-deps chromium
```

### Abrir o app

```bash
make run       # ou: uv run python -m puc
```

Abra <http://localhost:8765> e vá para a tela **Dados**.

## Entrar no SGA e no Canvas

1. Na tela **Dados**, informe o **SGA**: código de pessoa (ou matrícula) e a senha que você usa lá.
2. Informe o **Canvas**: sua conta `@pucminas.edu.br` e a senha.
3. Clique em **Salvar e atualizar**. A primeira leitura leva uns três minutos.
4. Se o Canvas pedir a confirmação em duas etapas, clique em **Conectar Canvas**. No Docker, clique também em **Abrir a janela do Canvas**, que aparece em seguida. Confirme e responda **Sim** a "Continuar conectado?". Depois, clique em **Atualizar agora**.

As senhas vão para o arquivo `.env` (na pasta do app ou no volume do Docker), que só o seu usuário lê. A página nunca as recebe de volta. Uma senha recusada pelo SGA não é tentada de novo, para não bloquear a conta.

## No dia a dia

- Abra o app e clique em **Atualizar agora** quando quiser dados novos. Nada é buscado sozinho.
- Sem Docker, `make sync` atualiza pelo terminal. `uv run python -m puc sync canvas` lê só o Canvas.
- Os alertas ligam em **Novidades** e só aparecem com o app aberto.
- `make` sozinho lista todos os comandos.

**Para atualizar o app sem Docker:** pare com `Ctrl+C`, rode `git pull`, `make install` e `make run`.

**Para apagar tudo sem Docker:** apague a pasta. Seus dados estão em `data/` e o login em `.env`, os dois dentro dela.

## Se algo der errado

| O que aparece | O que fazer |
|---|---|
| O Canvas pede para conectar de novo | Clique em **Conectar Canvas** de novo. |
| "O app está ocupado com outra tarefa" | Só uma leitura roda por vez. Espere terminar. |
| `Address already in use` no terminal | O app já está aberto em outro terminal. |
| Uma fonte com erro em **Dados** | A última cópia boa continua na tela. Se o erro persistir por dias, a página deve ter mudado: [abra uma issue](https://github.com/zezit/caderneta/issues/new/choose). |
| "A leitura veio vazia" | Comum entre semestres. A cópia anterior fica. |
| `port is already allocated`, no Docker | O app já está aberto. Veja com `docker ps`. |
| A janela do Canvas pede senha, no Docker | O app reiniciou e o endereço mudou. Volte em **Dados** e abra pelo botão. |
| A janela do Canvas não abre no WSL | Rode `wsl --update` no Windows e abra o terminal de novo. |

## Ajustes e limites

Se o app ler errado o seu curso, campus ou turno, crie `data/ajustes.json` (no Docker, `docker cp ajustes.json caderneta:/dados/data/`):

```json
{"curso_proprio": "Direito", "campus_proprio": "Betim", "turno": "MANHA"}
```

Para contar uma extracurricular como optativa, use o código dela: `{"extras_como_optativa": ["12345"]}`.

Se uma matéria aparece com outro nome na oferta, diga qual é. `re` é procurado no nome em maiúsculas e sem acento:

```json
{"materias": [{"codigo": "12345", "id": "conchas", "curto": "Conchas", "sigla": "Con.", "cor": "blue",
               "padroes": [{"re": "ACUSTICA DE CONCHAS"}, {"re": "SOM DOS MOLUSCOS", "horas": 36, "nota": "Aceita no lugar de Acústica de Conchas"}]}]}
```

O que é bom saber:

- Só foi testado com um aluno, de um curso.
- A tela de turmas do SGA só abre no período de solicitação. Fora dele, vale a última cópia.
- Datas vêm do calendário acadêmico e da página de matrícula. Sem publicação, ficam em branco.
- A carga das optativas vem da oferta da PUC Virtual. Sem ela, o app conta 80h e avisa.
- A grade do Coração Eucarístico só aparece se a coordenação do seu curso a publicar.
- Com mais de 12 matérias ou mais de dois semestres pela frente, só o próximo semestre é planejado.
- A média de **Meu curso** é calculada pelo app, ponderada pela carga. Não é o índice oficial.
- O app atende só `localhost`. Para o celular, há o `.ics` do calendário.
- **Outra pessoa vai usar neste computador?** Apague `data/` antes. Trocar o usuário em **Dados** tira os dados anteriores da tela, mas quem entrou no Canvas só pela janela não deixa o usuário salvo, e o app não percebe a troca.
