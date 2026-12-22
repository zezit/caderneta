# Leitura determinística

Mesmas cópias, mesmo resultado. Nada de IA, sorteio, comparação aproximada ou palpite.

1. **Coletar** guarda a cópia bruta. **Ler** é função pura da cópia: sem rede e sem relógio.
2. Formato inesperado é erro com mensagem, e a última cópia boa continua valendo.
3. Item ilegível nunca some em silêncio: vira aviso na tela Dados.
4. Valor ausente fica nulo e a tela diz isso. O app não inventa.
5. Listas saem em ordem definida. "Atrasado" e "faltam N dias" são calculados na tela.

`make check` monta os dados duas vezes, com ordens internas diferentes, e compara. `tests/test_deterministico.py` barra bibliotecas de IA e sites fora da PUC.

| Valor | Origem |
|---|---|
| Datas do semestre | PDF do calendário acadêmico e página Calendário de Matrícula |
| Limite de horas | quadro ao lado das turmas no SGA |
| Extracurricular que conta como optativa | nome na lista de optativas do SGA; `data/ajustes.json` acrescenta |
| Carga das optativas | PDF de oferta da PUC Virtual, pelo código da turma |

**Regras escritas à mão, de propósito** (não há fonte para ler):
- `materias` em `data/ajustes.json` (opcional, de cada pessoa): apelidos, cores e outros nomes de uma matéria nas ofertas. Sem isso, casa pelo nome do currículo.
- `semanas_letivas` (20) em `config/ajustes.json`: define qual fim de aulas do calendário vale.
- Tabela de horários das aulas, copiada da grade semanal do SGA.
