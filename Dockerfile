FROM python:3.15-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
ENV PLAYWRIGHT_BROWSERS_PATH=/navegador PATH=/app/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 TZ=America/Sao_Paulo
WORKDIR /app

# O login do Canvas pede uma janela: tela virtual (xvfb), espelhada no navegador da pessoa (x11vnc e noVNC).
RUN apt-get update && apt-get install -y --no-install-recommends tini tzdata libatomic1 xvfb x11vnc novnc && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*

COPY puc puc
COPY web web
COPY config config
COPY docker/entrar.sh /usr/local/bin/entrar

RUN useradd --uid 1000 --create-home aluno && install -d -o aluno -g aluno -m 700 /dados
USER aluno
ENV CADERNETA_PASTA=/dados CADERNETA_ENDERECO=0.0.0.0
VOLUME /dados
EXPOSE 8765 6080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8765/api/status', timeout=4)"]
ENTRYPOINT ["tini", "-g", "--", "entrar"]
