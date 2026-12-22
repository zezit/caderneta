<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/logo-escuro.svg">
    <img src="docs/imagens/logo.svg" alt="Caderneta" height="66">
  </picture>
</p>

<p align="center">O SGA e o Canvas da PUC Minas num lugar só, no seu computador.</p>

<p align="center">
  <a href="https://github.com/zezit/caderneta/actions/workflows/ci.yml"><img src="https://github.com/zezit/caderneta/actions/workflows/ci.yml/badge.svg" alt="Testes"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-MIT-18181b" alt="Licença MIT"></a>
  <img src="https://img.shields.io/badge/python-3.12%2B-18181b" alt="Python 3.12 ou mais novo">
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/grade-escuro.png">
  <img src="docs/imagens/grade.png" alt="Tela Minha grade: a semana montada, com a previsão de formatura">
</picture>

<p align="center"><sub>Todas as imagens usam dados inventados.</sub></p>

Quantas aulas ainda posso faltar? Quanto preciso tirar na última prova? O que vence esta semana? Que grade fecha meu curso mais cedo? As respostas existem, mas estão espalhadas entre o SGA, o Canvas, PDFs e planilhas. A Caderneta lê tudo isso com o seu login e responde numa tela.

O nome vem da caderneta escolar, o livrinho de notas, faltas e avisos que ficava com o aluno. Aqui também: os dados são seus e ficam com você.

> Projeto independente, feito por aluno. Não tem vínculo com a PUC Minas nem com a Instructure, dona do Canvas. O resultado oficial é sempre o do SGA.

## Experimente agora

**[Abrir a demonstração](https://zezit.github.io/caderneta/)**. É o app inteiro no navegador, com dados inventados: sem login e sem instalar nada.

## Use com os seus dados

### Com Docker, sem instalar mais nada

Com o [Docker](https://docs.docker.com/get-started/get-docker/) aberto, rode num terminal:

```bash
docker run -d --name caderneta -p 127.0.0.1:8765:8765 -p 127.0.0.1:6080:6080 -v caderneta:/dados ghcr.io/zezit/caderneta
```

Abra <http://localhost:8765>. Funciona em Windows, macOS e Linux. Nas próximas vezes, `docker start caderneta`.

### Sem Docker

Com o [uv](https://docs.astral.sh/uv/getting-started/installation/) instalado:

```bash
git clone https://github.com/zezit/caderneta.git
cd caderneta
make install   # dependências e o navegador que faz as leituras
make run       # abre em http://localhost:8765
```

### O primeiro acesso

1. Na tela **Dados**, informe usuário e senha do SGA e do Canvas e clique em **Salvar e atualizar**.
2. Se o Canvas pedir a confirmação em duas etapas, clique em **Conectar Canvas**, confirme na janela e atualize de novo.

A primeira leitura leva uns três minutos. Algum erro? O [guia de instalação](docs/instalacao.md) vai passo a passo.

## O que tem dentro

| | |
|---|---|
| ![Notas e faltas de uma matéria](docs/imagens/notas.png) | ![Prazos e atrasadas](docs/imagens/hoje.png) |
| **Notas e faltas**: quanto falta para 60 e quantas aulas ainda pode faltar. | **Hoje**: o que vence, o que atrasou e o que já foi entregue. |
| ![Calendário do mês](docs/imagens/provas.png) | ![Progresso no curso](docs/imagens/curso.png) |
| **Provas e calendário**: o mês inteiro, com arquivo `.ics` para o celular. | **Meu curso**: progresso, média por semestre e o que falta. |

- **Novidades**: o que mudou desde a última leitura, com alerta na área de trabalho se você quiser.
- **Avisos e mensagens**: avisos, caixa de entrada e fóruns. Ler aqui não marca como lido no Canvas.
- **Materiais** e **Cursos anteriores**: aulas, páginas e arquivos, inclusive o que você entregou. Só baixa o que você pedir.
- **Minha grade**, **O que pedir**, **Turmas** e **Optativas**: monta grades sem choque, com turmas de outros cursos e campi, e diz o que pedir em cada etapa da matrícula.
- **Busca geral** com `Ctrl+K` ou `/`.

## O que ela nunca faz

- **Não envia nada.** Não confirma matrícula, não aceita termo, não entrega atividade, não responde mensagem.
- **Não manda seus dados para ninguém.** Não há servidor, conta nem telemetria. Os dados e a senha ficam no seu computador.
- **Não usa IA nem palpite.** As mesmas cópias geram sempre o mesmo resultado. O que não dá para ler vira aviso na tela.

Os detalhes, e o que ainda assim você deve saber, estão em [SECURITY.md](SECURITY.md).

## Serve para mim?

Curso, campus e turno são lidos do SGA, então deve servir para outros cursos da graduação. **Mas só foi testada com um aluno, de um curso.** Se você é de outro curso, seu relato vale muito: [conte o que deu certo e o que não deu](https://github.com/zezit/caderneta/issues/new/choose).

Os limites conhecidos e os ajustes manuais estão no [guia de instalação](docs/instalacao.md#ajustes-e-limites).

## Documentação

- [Por que este projeto existe](docs/por-que.md)
- [Instalação, passo a passo](docs/instalacao.md)
- [Como funciona por dentro](docs/arquitetura.md)
- [Como criar uma tela ou ler uma fonte nova](docs/contexto/integracoes.md)
- [Como contribuir](CONTRIBUTING.md)
- [O que mudou em cada versão](CHANGELOG.md)

**In English:** Caderneta is a local, read-only app that brings together the two student systems of PUC Minas, a Brazilian university: grades, absences, deadlines, messages, course files and enrollment planning. It runs on your machine and sends your data nowhere. [Try it in your browser](https://zezit.github.io/caderneta/) with made-up data.

## Licença

[MIT](LICENSE). Use, mude e compartilhe.
