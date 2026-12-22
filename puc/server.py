"""Servidor local: interface, dados, contas e as tarefas que abrem o navegador."""
import json
import pathlib
import re
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import arquivos, contas, novidades
from .sync import ler_status

_TIPOS = {"index.html": "text/html", "styles.css": "text/css", "regras.js": "text/javascript", "tabela.js": "text/javascript", "app.js": "text/javascript",
          "modulos.js": "text/javascript", "busca.js": "text/javascript", "icone.svg": "image/svg+xml"}
_JUNTOS = {"telas.js": "text/javascript", "telas.css": "text/css"}      # todos os arquivos de web/telas, em ordem

def criar(dados, web, atualizar, porta=8765, env=None, conectar=None, ao_salvar=None, so_canvas=None, rotulos=None, baixar=None,
          endereco="127.0.0.1", janela="") -> ThreadingHTTPServer:
    dados, web = pathlib.Path(dados), pathlib.Path(web)
    estado = {"rodando": False, "erro": "", "tarefa": "", "baixar": None}
    tarefas = {"/api/sync": ("sync", atualizar), "/api/sync-canvas": ("sync-canvas", so_canvas), "/api/canvas": ("canvas", conectar)}
    trava = threading.Lock()

    def em_segundo_plano(fazer):
        try:
            fazer()
        except Exception as e:
            estado["erro"] = str(e).split("\n")[0][:200]
        finally:
            estado["rodando"] = False

    class Tratador(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def enviar(self, codigo, corpo=b"", tipo="application/json"):
            self.send_response(codigo)
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def local(self):
            # barra DNS rebinding: só aceita quem chamou pelo nome local
            return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

        def enviar_arquivo(self, arquivo):
            with arquivo.open("rb") as f:
                self.send_response(200)
                for nome, valor in arquivos.cabecalhos(arquivo).items():
                    self.send_header(nome, valor)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                try:
                    shutil.copyfileobj(f, self.wfile, 256 * 1024)
                except ConnectionError:
                    pass                    # a pessoa fechou a aba no meio

        def corpo(self, limite):
            tamanho = int(self.headers.get("Content-Length", ""))
            if not 0 < tamanho <= limite:
                raise ValueError
            return self.rfile.read(tamanho)

        def do_GET(self):
            if not self.local():
                return self.enviar(403)
            caminho = self.path.split("?")[0]
            nome = caminho.lstrip("/") or "index.html"
            if nome in _TIPOS:
                return self.enviar(200, (web / nome).read_bytes(), _TIPOS[nome])
            if nome in _JUNTOS:
                partes = sorted((web / "telas").glob("*" + pathlib.Path(nome).suffix))
                return self.enviar(200, b"\n".join(p.read_bytes() for p in partes), _JUNTOS[nome])
            if (m := re.fullmatch(r"/api/modulo/([a-z_]+)", caminho)) and (dados / "modulos" / f"{m[1]}.json").exists():
                return self.enviar(200, (dados / "modulos" / f"{m[1]}.json").read_bytes())
            if caminho == "/api/dados" and (dados / "dados.json").exists():
                return self.enviar(200, (dados / "dados.json").read_bytes())
            if caminho == "/api/contas" and env:
                return self.enviar(200, json.dumps(contas.resumo(env)).encode())
            if caminho == "/api/novidades":
                return self.enviar(200, json.dumps(novidades.ler(dados)).encode())
            if caminho == "/api/arquivos":
                return self.enviar(200, json.dumps(arquivos.listar(dados / "arquivos")).encode())
            if caminho.startswith("/api/arquivo/") and (a := arquivos.caminho(dados / "arquivos", caminho[13:])):
                return self.enviar_arquivo(a)
            if caminho == "/api/status":
                return self.enviar(200, json.dumps({"fontes": ler_status(dados), "modulos": rotulos or {}, "janela": janela, **estado}).encode())
            self.enviar(404)

        def do_POST(self):
            # o cabeçalho próprio impede que outro site use estas rotas
            if not self.local() or self.headers.get("X-PUC") != "1":
                return self.enviar(403)
            if self.path == "/api/contas" and env:
                return self.salvar_contas()
            nome, fazer = tarefas.get(self.path, ("", None))
            if self.path == "/api/baixar" and baixar:
                try:
                    ids = arquivos.ler_pedido(self.corpo(8192))
                except ValueError:
                    return self.enviar(400)
                nome, fazer = "baixar", lambda: baixar(ids, lambda andamento: estado.update(baixar=andamento))
            if not fazer:
                return self.enviar(404)
            with trava:              # o perfil do navegador só abre uma vez: uma tarefa por vez
                if estado["rodando"]:
                    return self.enviar(409)
                estado.update(rodando=True, erro="", tarefa=nome, baixar=None)
            threading.Thread(target=em_segundo_plano, args=(fazer,), daemon=True).start()
            self.enviar(202)

        def salvar_contas(self):
            try:
                novos = json.loads(self.corpo(4096))
                with trava:
                    if estado["rodando"]:
                        return self.enviar(409)
                    trocou = contas.salvar(env, novos)
                    if ao_salvar:
                        ao_salvar(novos, trocou)
            except ValueError:
                return self.enviar(400)
            except OSError:
                return self.enviar(500)
            self.enviar(204)

    return ThreadingHTTPServer((endereco, porta), Tratador)
