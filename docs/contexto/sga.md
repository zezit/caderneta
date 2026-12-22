# SGA

Páginas montadas no servidor (SilverStream), sem API. Base: `https://www.sistemas.pucminas.br`.

| Dado | Página |
|---|---|
| Login | `/sgaaluno4/` leva a `pgAln_LoginSSL.html`; modalidade `9` é Graduação |
| Currículo e notas finais | `/sga4/.../pgAln_DefCurricular.html`, relatório em PDF capturado de `**/Crystal/Relatorio/**` |
| Turmas e limite de horas | `/sgaaluno4/.../pgAln_PmInstrucoesSPE.html`, função `abreSolicitacao()`, frames `PmTurmas` e `PmTurmasOpcao` |
| Aulas e faltas do semestre | `/sgaaluno4/.../pgAln_NotaFrequencia2.html` |
| Datas das faltas | `pgAln_Faltas.html?prSeqTurma=&prAno=&prSem=` (abre só para ler) |

- **Horário da turma:** blocos de 4 dígitos no `onmouseover`: tipo, turno, dia (2 = segunda), aula. A tabela de horas está em `puc/parsers/sga_turmas.py`.
- **Notas do semestre:** a mesma página traz as notas, mas o app não as lê nem guarda; elas vêm do Canvas. `recortar_pagina` fica só com o cabeçalho de cada disciplina.
- **Nunca** clicar em "Confirmar Opções", aceitar contrato ou registrar ciência de termo. O contexto recusa todo diálogo.
- **Termo de Ciência:** depois do login o SGA pode abrir `pgCAD_TermoCiencia.html`. As outras páginas continuam abrindo direto.
- **Senha recusada não é reenviada:** `data/recusa_sga` guarda o hash do par recusado.
- A primeira visita depois de um tempo parado pode vir incompleta: repete-se uma vez.
- A tela de turmas só abre no período de solicitação. Fora dele vale a última cópia.
- O aplicativo de celular não é usado: o site traz os mesmos dados.
