---
name: sincronizar
description: Use para atualizar os dados reais do SGA e do Canvas e conferir o resultado sem expor conteúdo.
---
1. Confira que nenhuma janela do app está aberta e que `/api/status` diz `rodando: false`: o navegador só abre uma vez.
2. Rode em segundo plano `uv run python -m puc sync` (ou `sync canvas`, `sync sga`). Leva de 1 a 3 minutos.
3. Toda linha final deve dizer `ok`. Em erro de login, não insista: peça para usar a tela Dados.
4. Rode `make check`. Ao conferir, mostre contagens e formatos, nunca nomes, notas ou mensagens.
