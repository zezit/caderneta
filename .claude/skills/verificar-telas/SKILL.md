---
name: verificar-telas
description: Use depois de mexer em web/ para ver as telas funcionando num navegador.
---
1. Rode `uv run python scripts/ver_telas.py --saida <pasta temporária>`. Ele sobe o app em outra porta com as amostras de `tests/amostras`, abre cada tela no claro, no escuro e em 390px, e guarda as imagens.
2. O comando falha se houver erro no console, tela vazia ou rolagem lateral no celular.
3. Abra as imagens das telas que mudaram e olhe: texto cortado, sobreposição, coluna escondida.
