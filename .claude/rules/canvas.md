---
paths:
  - "puc/collect/canvas.py"
  - "puc/integracoes/**"
---
- Rede só em `coletar`, com `canvas.lote([...])`. Só GET. Nunca laço de `canvas.api` por item.
- `montar` é pura: sem rede, sem relógio. Datas saem por `texto.data_local`.
- `None` no lote é item fechado (403/404): trate como ausente e conte, não esconda.
- Mensagens sempre com `auto_mark_as_read=false`.
- Guarde só os campos que a tela usa. Nada de e-mail, CPF ou dados de colegas além do nome.
