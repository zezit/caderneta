# Caderneta

App local que lê o SGA e o Canvas da PUC Minas e mostra matrícula, notas, faltas, avisos e materiais. Python 3.12 com `uv` e biblioteca padrão no servidor, JavaScript puro na tela, tudo em português.

## Regras que não mudam
- **Só leitura.** Nunca confirmar, enviar, entregar ou aceitar nada no SGA ou no Canvas.
- **Determinístico.** O app não usa IA nem palpite: mesma cópia, mesmo resultado. Ver `docs/contexto/determinismo.md`.
- **Privado.** Não abrir `.env` nem o conteúdo de `data/`. Amostras de teste são inventadas.

## Comandos
- `make test`: todos os testes. `make check`: a leitura se repete. `make sync`: atualização real.
- `uv run python -m puc sync canvas`: só o Canvas.

## Mapa
- `puc/collect/`: navegador e rede. `puc/parsers/`: arquivos do SGA e da coordenação.
- `puc/integracoes/`: um arquivo por fonte nova. `web/telas/`: um arquivo por tela.
- `puc/build.py` e `web/regras.js`: matrícula e formatura.
- `docs/contexto/`: decisões, fatos sobre SGA e Canvas, armadilhas. Comece pelo README de lá.

Commits pequenos, em português, com emoji: `✨ feat(canvas): lê avisos`. Push só quando a pessoa pedir: o repositório é público.
