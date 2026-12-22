import hashlib
import os
import subprocess
import sys
from . import app, modulos, server, sync

def main():
    comando = sys.argv[1] if len(sys.argv) > 1 else "servir"
    if comando == "servir":
        s = server.criar(app.DADOS, app.WEB, app.atualizar, env=app.ENV, rotulos=modulos.rotulos(),
                          so_canvas=lambda: app.atualizar(sistemas=("canvas",)), conectar=app.conectar_canvas, baixar=app.baixar,
                          ao_salvar=lambda novos, trocou: app.ao_salvar(app.DADOS, novos, trocou),
                          endereco=os.environ.get("CADERNETA_ENDERECO") or "127.0.0.1", janela=os.environ.get("CADERNETA_JANELA", ""))
        print("Aberto em http://localhost:8765  (Ctrl+C para parar)", flush=True)
        try:
            s.serve_forever()
        except KeyboardInterrupt:
            pass
    elif comando == "sync":
        falha = ""
        try:
            sistemas = tuple(sys.argv[2:]) or ("sga", "canvas")
            if not set(sistemas) <= {"sga", "canvas"}:
                sys.exit("uso: python -m puc sync [sga] [canvas]")
            app.atualizar(lambda fonte, s: print(f"  {fonte}: {s:.0f}s", flush=True), sistemas)
        except ValueError as e:
            falha = str(e)
        for fonte, s in sync.ler_status(app.DADOS).items():
            print(f"{fonte}: {'ok' if s['ok'] else 'erro - ' + s['mensagem']}")
        if falha:
            sys.exit(falha)
    elif comando == "remontar":
        sync.remontar(app.DADOS, app.montar, app.PARSERS)
        modulos.remontar(app.DADOS)
        print("dados.json gerado a partir das cópias em data/raw")
    elif comando == "impressao":
        print(hashlib.sha256(app.gerar(app.DADOS)).hexdigest())
    elif comando == "conferir":        # monta duas vezes, em processos com ordem interna diferente
        processos = [subprocess.Popen([sys.executable, "-m", "puc", "impressao"], env={**os.environ, "PYTHONHASHSEED": semente},
                                      stdout=subprocess.PIPE, text=True) for semente in ("1", "2")]
        a, b = (p.communicate()[0].strip() for p in processos)
        if not a or a != b:
            sys.exit("As duas montagens saíram diferentes ou uma falhou")
        print(f"Mesmas cópias, mesmo resultado: {a[:16]}")
    elif comando == "login":
        print("Termine o login na janela que vai abrir (responda Sim para continuar conectado).")
        try:
            app.conectar_canvas()
        except sync.ErroColeta as e:
            sys.exit(str(e))
        print("Canvas conectado.")
    else:
        sys.exit("uso: python -m puc [servir|sync|remontar|conferir|login]")

main()
