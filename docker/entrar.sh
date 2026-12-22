#!/bin/sh
# Sobe a tela virtual do login do Canvas e depois o app.
set -eu
umask 077

# O contêiner anterior pode ter parado com o navegador aberto: a trava dele não vale mais.
rm -f "$CADERNETA_PASTA"/data/perfil/Singleton* /tmp/.X99-lock

# Outros sites abertos no navegador alcançam localhost: a janela só abre com esta senha, nova a cada início.
senha=$(python -c 'import secrets; print(secrets.token_hex(4))')
x11vnc -storepasswd "$senha" /tmp/janela >/dev/null 2>&1

Xvfb :99 -screen 0 1300x900x24 -nolisten tcp >/dev/null 2>&1 &
export DISPLAY=:99
# sem gerenciador de janelas, o teclado não chega ao navegador
(until matchbox-window-manager -use_titlebar no; do sleep 0.2; done) >/dev/null 2>&1 &
x11vnc -display WAIT:99 -localhost -forever -shared -rfbauth /tmp/janela -quiet >/dev/null 2>&1 &
websockify --web /novnc 6080 127.0.0.1:5900 >/dev/null 2>&1 &

export CADERNETA_JANELA="http://localhost:6080/vnc.html#autoconnect=1&resize=scale&password=$senha"
exec python -m puc "$@"
