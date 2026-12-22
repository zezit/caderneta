#!/usr/bin/env bash
# Sobe a imagem numa pasta vazia e confere o app, a janela de login e o usuário comum. Uso: conferir_docker.sh IMAGEM
set -euo pipefail
nome="caderneta-teste-$$"
trap 'docker logs "$nome" 2>&1 | tail -20; docker rm -f "$nome" >/dev/null' EXIT
docker run -d --name "$nome" -p 127.0.0.1::8765 -p 127.0.0.1::6080 "$1" >/dev/null
app=$(docker port "$nome" 8765/tcp | head -1)
janela=$(docker port "$nome" 6080/tcp | head -1)
for _ in $(seq 40); do curl -sf -o /dev/null "http://$app/" && curl -sf -o /dev/null "http://$janela/vnc.html" && break; sleep 0.5; done
curl -sf "http://$app/" | grep -q '<title>Caderneta</title>'
curl -sf "http://$janela/vnc.html" >/dev/null
curl -sf "http://$app/api/status" | grep -q 'password='
test "$(curl -s -o /dev/null -w '%{http_code}' -H 'Host: outro.example' "http://$app/api/status")" = 403
test "$(docker exec "$nome" id -u)" = 1000
# a janela de verdade: abre a tela de login, sem usuário nem senha, e desiste
test "$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'X-PUC: 1' "http://$app/api/canvas")" = 202
sleep 6
curl -sf "http://$app/api/status" | grep -q '"rodando": true'
docker exec "$nome" sh -c 'ls /dados/data/perfil >/dev/null'
docker exec "$nome" sh -c 'grep -qs matchbox /proc/[0-9]*/comm'      # sem ele, ninguém digita na janela
echo "Imagem conferida."
