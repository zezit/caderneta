"""Abre cada tela com dados inventados e guarda imagens. Falha com erro no console, tela vazia ou rolagem lateral.

uso: uv run python scripts/ver_telas.py --saida PASTA [--telas avisos,notas]
"""
import argparse
import pathlib
import sys
import tempfile
import threading

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "scripts")]
from playwright.sync_api import sync_playwright  # noqa: E402
import exemplo  # noqa: E402

FIXAS = ["grade", "pedido", "curso", "turmas", "optativas", "dados"]

def conferir_casca(navegador, base, problemas):
    """O que só aparece usando: página aberta não volta ao topo, acento composto e app fechado no meio."""
    pagina = navegador.new_page()
    pagina.goto(f"{base}/#avisos")
    pagina.wait_for_selector("#avisos-busca")
    abriu = pagina.evaluate("""async () => {
        for (const b of [...document.querySelectorAll('#tela [data-acao="abrir"]')].map(b => b.id)) {
            document.getElementById(b).click();
            const f = document.querySelector('iframe.pagina');
            if (!f) continue;
            f.marcado = true;
            desenhar();
            return document.querySelector('iframe.pagina').marcado === true && document.querySelectorAll('#avisos-busca').length === 1;
        }
        return null;
    }""")
    if not abriu:
        problemas.append(f"avisos: a página aberta foi recriada ao redesenhar ({abriu})")
    acento = pagina.evaluate("""() => {
        const c = document.getElementById('avisos-busca');
        c.focus(); c.value = '~';
        c.dispatchEvent(new InputEvent('input', {bubbles: true, isComposing: true}));
        const mesmo = document.getElementById('avisos-busca') === c;
        c.value = 'ã';
        c.dispatchEvent(new CompositionEvent('compositionend', {bubbles: true}));
        return mesmo && document.getElementById('avisos-busca').value === 'ã';
    }""")
    if not acento:
        problemas.append("avisos: o acento composto se perde na pesquisa")
    buscou = pagina.evaluate("""async () => {
        MODULOS.hoje = {falta: true, velho: true};             // como depois da primeira atualização
        abrirBusca();
        await new Promise(f => setTimeout(f, 400));
        const nota = document.getElementById('busca-nota').textContent;
        document.getElementById('busca').close();
        return nota;
    }""")
    if "Sem dados" in buscou:
        problemas.append(f"busca: não lê o que chegou depois da primeira atualização ({buscou})")
    limpar = "TAB.historico.filtros = {nome: {marcados: ['X'], texto: ''}}; zerarTabelas(); Object.keys(TAB.historico.filtros).length"
    if pagina.evaluate(limpar) != 0:
        problemas.append("troca de conta: o filtro da pessoa anterior continua")
    pagina.route("**/api/**", lambda r: r.abort())
    pagina.evaluate("iniciar('sync')")
    pagina.wait_for_timeout(200)
    if "app foi fechado" not in pagina.inner_text("#toast") or pagina.evaluate("STATUS.rodando"):
        problemas.append("app fechado: a tela não avisa")
    pagina.close()

def conferir_demo(navegador, problemas):
    """A demonstração do GitHub Pages: num subendereço, sem servidor, sem campo de senha e com todas as telas."""
    with tempfile.TemporaryDirectory() as t:
        exemplo.gerar(pathlib.Path(t) / "caderneta")
        s = exemplo.servir_arquivos(t)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        pagina = navegador.new_page(viewport={"width": 390, "height": 860})
        pagina.on("pageerror", lambda e: problemas.append(f"demo: {e}"))
        pagina.on("console", lambda m: m.type == "error" and problemas.append(f"demo: {m.text}"))
        pagina.goto(f"http://127.0.0.1:{s.server_address[1]}/caderneta/")
        pagina.wait_for_selector("#tela > *")
        for tela in FIXAS + pagina.evaluate("TELAS.map(t => t.id)"):
            pagina.evaluate("id => { location.hash = id; }", tela)
            pagina.wait_for_timeout(120)
            texto = pagina.inner_text("#tela")
            if len(texto.strip()) < 10 or "Ainda não há dados" in texto or pagina.locator("input[type=password]").count():
                problemas.append(f"demo, {tela}: vazia ou com campo de senha")
            if pagina.evaluate("document.documentElement.scrollWidth - innerWidth") > 0:
                problemas.append(f"demo, {tela}: sobra na largura")
        if pagina.evaluate("new Date().getFullYear() * 100 + new Date().getMonth()") != 202611:
            problemas.append("demo: o relógio não está no dia dos dados")
        pagina.evaluate("location.hash = 'dados'")
        pagina.click("[data-sync]")
        try:
            pagina.wait_for_selector("text=Esta é a demonstração", timeout=5000)
        except Exception:
            problemas.append("demo: Atualizar não explica que é demonstração")
        pagina.close()
        s.shutdown()
        s.server_close()

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--saida", required=True)
    a.add_argument("--telas", default="")
    args = a.parse_args()
    saida = pathlib.Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)
    problemas = []
    with tempfile.TemporaryDirectory() as t:
        pasta = pathlib.Path(t)
        s = exemplo.servir(pasta)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{s.server_address[1]}"
        with sync_playwright() as p:
            navegador = p.chromium.launch()
            for modo, largura, tema in (("claro", 1360, "light"), ("escuro", 1360, "dark"), ("celular", 390, "light")):
                pagina = navegador.new_page(viewport={"width": largura, "height": 860}, color_scheme=tema)
                atual = [""]
                pagina.on("pageerror", lambda e: problemas.append(f"{atual[0]}: {e}"))
                pagina.on("console", lambda m: m.type == "error" and problemas.append(f"{atual[0]}: {m.text}"))
                pagina.goto(base)
                pagina.wait_for_selector("#tela > *")
                ids = args.telas.split(",") if args.telas else FIXAS + pagina.evaluate("TELAS.map(t => t.id)")
                for tela in ids:
                    atual[0] = f"{tela} ({modo})"
                    pagina.goto(f"{base}/#{tela}")
                    pagina.wait_for_timeout(150)
                    try:
                        pagina.wait_for_function("!document.getElementById('tela').innerText.includes('Carregando')", timeout=5000)
                    except Exception:
                        pass                                # a conta logo abaixo acusa
                    if len(pagina.inner_text("#tela").strip()) < 10 or "Carregando" in pagina.inner_text("#tela"):
                        problemas.append(f"{atual[0]}: tela vazia")
                    sobra = pagina.evaluate("document.documentElement.scrollWidth - innerWidth")
                    if sobra > 0:
                        problemas.append(f"{atual[0]}: sobra {sobra}px na largura")
                    pagina.screenshot(path=saida / f"{tela}-{modo}.png", full_page=True)
                    if tela == "notas":                     # a matéria aberta junta as duas fontes
                        pagina.click("text=Matéria Inventada A")
                        if not all(t in pagina.inner_text("#tela") for t in ("Atividades", "Faltas", "limite 20")):
                            problemas.append(f"{atual[0]}: a matéria aberta não mostra notas e faltas")
                        pagina.screenshot(path=saida / f"notas-aberta-{modo}.png", full_page=True)
                    campo = pagina.locator("#tela input[type=text][data-acao]").first
                    if campo.count():                       # redesenhar a cada letra não pode perder o foco
                        campo.click()
                        pagina.keyboard.type("abc", delay=20)
                        if campo.input_value() != "abc":
                            problemas.append(f"{atual[0]}: o campo de pesquisa perde o que é digitado")
                        campo.fill("")
                pagina.close()
            conferir_casca(navegador, base, problemas)
            conferir_demo(navegador, problemas)
            navegador.close()
        s.shutdown()
        s.server_close()
    print("\n".join(problemas) or f"Telas sem problemas. Imagens em {saida}")
    sys.exit(bool(problemas))

main()
