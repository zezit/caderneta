# Por que este projeto existe

Um aluno da PUC Minas depende de dois sistemas que não conversam entre si. O SGA cuida da vida acadêmica: matrícula, faltas, currículo. O Canvas cuida das aulas: atividades, notas, avisos, arquivos. O resto está em PDFs e planilhas que a coordenação publica.

Nada disso está escondido. O problema é que **as perguntas do dia a dia caem no meio**, e quem junta as partes é o aluno, à mão.

| A pergunta | Onde está a informação | O que falta |
|---|---|---|
| Quantas aulas ainda posso faltar? | SGA | O SGA mostra quantas você teve. O limite de 25% é conta sua. |
| Quanto preciso tirar para passar? | Canvas | Somar atividade por atividade e lembrar da dispensada, do peso e da reavaliação. |
| O que vence esta semana? | Canvas, em cada curso | Um lugar que separe o que já foi entregue, o que atrasou e o que ainda aceita entrega. |
| O que mudou desde ontem? | SGA e Canvas | Abrir os dois e lembrar de como estavam. |
| Que grade fecha meu curso mais cedo? | Relatório em PDF, tela de turmas, PDFs e planilhas de outros cursos e campi | Cruzar tudo sem choque de horário nem deslocamento impossível entre campi. |
| Tenho cópia do que entreguei em 2022? | Canvas, curso por curso | Guardar antes de perder o acesso. |

Fazer isso uma vez é chato. O custo de verdade é errar: passar do limite de faltas sem perceber, perder uma etapa da matrícula, descobrir no último semestre que faltavam horas de optativa.

## Por que um app no seu computador

Um site que fizesse isso precisaria da senha do SGA de cada aluno e guardaria notas, faltas e mensagens de todo mundo. É um risco grande demais para resolver um problema de conveniência. Rodando na sua máquina, a senha e os dados não saem dela, e o código aberto permite conferir.

O preço é real: é preciso ter o Docker ou instalar, e no celular só chega o calendário.

## Por que só leitura

Confirmar matrícula ou entregar trabalho tem consequência e não dá para desfazer. Um erro do app na leitura mostra um número errado, que se confere no SGA. Um erro na escrita custaria uma vaga. Por isso ela mostra o que pedir e quem pede é você.

## Por que sem IA

Nota e falta não admitem "provavelmente". Cada leitura segue uma regra escrita, que tem teste e dá sempre o mesmo resultado. Quando uma página muda e a regra deixa de servir, o app avisa e mantém a última cópia boa, em vez de adivinhar.

A IA ajudou a escrever o código. Ela não participa quando o app roda.

## O que este projeto não quer ser

- Um substituto do SGA ou do Canvas. O resultado oficial está lá.
- Um jeito de burlar presença, prazo ou vaga.
- Um serviço com cadastro.

O melhor fim para a Caderneta seria não ser mais necessária, porque os sistemas oficiais passaram a responder a essas perguntas.
