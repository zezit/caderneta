FROM python:3.12-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
ENV PLAYWRIGHT_BROWSERS_PATH=/navegador PATH=/app/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 TZ=America/Sao_Paulo
WORKDIR /app

# O login do Canvas pede uma janela: tela virtual (xvfb), espelhada no navegador da pessoa (x11vnc e noVNC).
RUN apt-get update && apt-get install -y --no-install-recommends tini tzdata libatomic1 xvfb matchbox-window-manager x11vnc websockify && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:b1003a11b6e6e8d8f7f5e5586daae7f8ca651d8aee0aa155ff9ac841c48f52c6 https://github.com/novnc/noVNC/archive/refs/tags/v1.7.0.tar.gz /tmp/novnc.tar.gz
RUN mkdir /novnc && tar -xzf /tmp/novnc.tar.gz -C /novnc --strip-components=1 && rm /tmp/novnc.tar.gz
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
