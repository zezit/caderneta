---
name: nova-integracao
description: Use ao criar ou alterar uma fonte de dados do Canvas ou do SGA e a tela dela.
---
1. Leia `docs/contexto/integracoes.md` e o arquivo do sistema (`canvas.md` ou `sga.md`).
2. Escreva `tests/amostras/<nome>.json` com dados inventados no formato que `coletar` devolve, incluindo campo nulo, item fechado e lista vazia.
3. Escreva os testes de `montar` em `tests/test_<nome>.py` e veja falhar.
4. Escreva `puc/integracoes/<nome>.py` (`SISTEMA`, `TITULO`, `ORIGEM`, `coletar`, `montar`).
5. Escreva `web/telas/<nome>.js` com `registrarTela({...})` e, se precisar, `web/telas/<nome>.css`.
6. Rode `make test`. Para a tela, use a skill `verificar-telas`.
