.DEFAULT_GOAL := help
.PHONY: help install demo env login run sync rebuild check telas test clean

help: ## lista os comandos
	@awk -F":.*## " '/^[a-z]+:.*## / {printf "  make %-9s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## instala as dependências e o navegador
	uv sync
	uv run playwright install chromium
	@git config core.hooksPath .githooks 2>/dev/null || true

demo: ## abre o app com dados inventados, sem login
	uv run python scripts/exemplo.py

env: ## cria o .env (não sobrescreve um existente)
	@if [ -f .env ]; then echo ".env já existe"; else cp .env.example .env && echo ".env criado: preencha usuário e senha"; fi
	@chmod 600 .env

login: ## conecta o Canvas pelo terminal (o app também faz isso)
	uv run python -m puc login

run: ## abre o app em http://localhost:8765
	uv run python -m puc

sync: ## atualiza os dados do SGA e do Canvas
	uv run python -m puc sync

rebuild: ## remonta os dados a partir das cópias já baixadas
	uv run python -m puc remontar

check: ## confere que as mesmas cópias geram sempre o mesmo resultado
	uv run python -m puc conferir

telas: ## abre todas as telas com dados inventados e guarda imagens
	uv run python scripts/ver_telas.py --saida /tmp/puc-telas

test: ## roda os testes (Python e JavaScript ao mesmo tempo)
	@$(MAKE) -s -j2 test-py test-js

test-py:
	uv run pytest -q -n 4
test-js:
	node --test tests/*.test.js

clean: ## apaga caches (não toca em data/ nem no .env)
	rm -rf .pytest_cache
	find puc tests -name __pycache__ -type d -exec rm -rf {} +
