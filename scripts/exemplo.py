"""Dados inventados do app inteiro e a demonstração, que é um site só de arquivos: o mesmo do GitHub Pages.

uso: uv run python scripts/exemplo.py            abre em http://localhost:8766
     uv run python scripts/exemplo.py PASTA      só gera os arquivos na pasta
"""
import functools
import http.server
import json
import pathlib
import shutil
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ)]
from puc import app, build, integracoes, modulos, novidades, server, sync  # noqa: E402

CURSO, HOJE, NOITE = "Curso de Exemplo", "2026-12-21", ("19:00", "19:50", "20:50", "21:40")

def _aulas(*dias):
    """"seg1" são as duas primeiras aulas da noite de segunda; "seg2", as duas últimas."""
    return [[d[:3], h] for d in dias for h in (NOITE[:2] if d.endswith("1") else NOITE[2:])]

def _materia(codigo, nome, horas, periodo, **resto):
    return {"codigo": codigo, "nome": nome, "horas": horas, "periodo": periodo, **resto}

CURRICULO = {
    "curriculo": "00000", "curso": CURSO, "turno": "NOITE", "horas_curso": 3600, "horas_aluno": 2440, "acg_exigidas": 100, "acg_feitas": 60, "optativas_feitas": 80,
    "cursadas": [{"codigo": str(100 + i), "sem": sem, "nome": nome, "nota": nota, "horas": horas} for i, (sem, nome, nota, horas) in enumerate([
        ("2024/1", "Lógica de Brinquedo", 78, 80), ("2024/1", "Desenho de Mapas", 91, 80), ("2024/2", "Física dos Balões", 66, 80), ("2024/2", "História das Pontes", 84, 40),
        ("2025/1", "Química da Cozinha", 73, 80), ("2025/1", "Redação de Bilhetes", 95, 40), ("2025/2", "Estatística de Dados de Seis Lados", 70, 80),
        ("2025/2", "Mecânica dos Relógios", 81, 80), ("2026/1", "Eletrônica de Vagalumes", 88, 80), ("2026/1", "Hidráulica de Fontes", 76, 80)])],
    "em_curso": [{"codigo": "200", "nome": "Matéria Inventada A", "horas": 80}, {"codigo": "201", "nome": "Matéria Inventada B", "horas": 40}],
    "extras": [],
    "a_cursar": [_materia("301", "Acústica de Conchas", 80, 7), _materia("302", "Topografia Lunar", 80, 7), _materia("303", "Ética dos Robôs", 40, 7),
                 _materia("304", "Projeto de Moinhos", 80, 8), _materia("305", "Gestão de Bibliotecas", 40, 8), _materia("306", "Optativa II", 80, 8)]}

def _turma(nome, turma, *dias, opt=False):
    return {"nome": nome.upper(), "turma": turma, "opt": opt, "slots": _aulas(*dias)}

TURMAS = [_turma("Acústica de Conchas", "3001.1.01", "seg1", "qua1"), _turma("Acústica de Conchas", "3001.1.02", "ter2", "qui2"), _turma("Topografia Lunar", "3002.1.01", "seg2", "qua2"),
          _turma("Ética dos Robôs", "3003.1.01", "sex1"), _turma("Projeto de Moinhos", "3004.1.01", "ter1", "qui1"), _turma("Gestão de Bibliotecas", "3005.1.01", "sex2"),
          _turma("Origami Aplicado", "4001.1.01", "ter2", "qui2", opt=True), _turma("Fotografia de Nuvens", "4002.1.01", "sex2", opt=True), _turma("Jogos de Tabuleiro", "4003.1.01", opt=True)]
FORA = [{"nome": "ÉTICA DOS ROBÔS", "horas": 40, "campus": "Coração Eucarístico", "turno": "NOITE", "turma": "5001.1", "curso": "Filosofia", "slots": _aulas("ter2")},
        {"nome": "GESTÃO DE BIBLIOTECAS", "horas": 40, "campus": "São Gabriel", "turno": "NOITE", "turma": "5002.1", "curso": "Biblioteconomia", "slots": _aulas("qui2")}]
CALENDARIO = {"2027/1": {"aulas_inicio": "2027-02-08", "aulas_fim_20": "2027-06-26", "formatura": ["2027-03-01", "2027-03-12"], "colacao": ["2027-07-19", "2027-08-06"]}}
MATRICULA = {"semestre": "2027/1", "plano": ["2026-12-14", "2027-01-11"], "alteracao": ["2027-01-25", "2027-02-05"]}

def preparar(pasta):
    """Monta em `pasta` o que uma atualização deixaria em data/."""
    (pasta / "modulos").mkdir()
    lida = {"ok": True, "quando": "21/12/2026 20:00", "mensagem": ""}
    status, vistas = {fonte: lida for fonte in sync.ARQUIVOS}, []
    for nome, m in integracoes.todas().items():
        bruto = json.loads((RAIZ / "tests/amostras" / f"{nome}.json").read_text(encoding="utf-8"))
        resultado = m.montar(bruto)
        (pasta / "modulos" / f"{nome}.json").write_text(json.dumps(resultado, ensure_ascii=False), encoding="utf-8")
        if hasattr(m, "novidades"):
            vistas.append([{**n, "sistema": m.SISTEMA} for n in novidades.comparar({}, m.novidades(resultado))])
        status[nome] = lida
    for quando, lista in (("2026-12-20T08:05:00", [l[-1] for l in vistas]), ("2026-12-21T20:00:00", [n for l in vistas for n in l[:3]])):
        novidades.guardar(pasta, [{**n, "quando": quando} for n in lista])
    dados = build.montar(CURRICULO, TURMAS, [], FORA, build.carregar_config(RAIZ / "config"), hoje=HOJE, perfil={"curso": CURSO, "campus": "São Gabriel", "turno": "NOITE"},
                         cargas={"4001.1.01": 80, "4002.1.01": 40, "4003.1.01": 80}, aluno={"nome": "Fulana de Tal Exemplo", "foto": ""}, calendario=CALENDARIO, matricula=MATRICULA)
    (pasta / "dados.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    (pasta / "status.json").write_text(json.dumps(status), encoding="utf-8")

def nada(*_):
    raise ValueError("Esta é a demonstração: nada é buscado. Para usar com os seus dados, rode make run.")

def servir(pasta, porta=0):
    preparar(pasta)
    return server.criar(pasta, app.WEB, nada, porta=porta, env=pasta / ".env", conectar=nada, so_canvas=nada, baixar=nada, rotulos=modulos.rotulos())

def gerar(destino):
    """A demonstração em arquivos: as telas do app, sem mudança, e demo.js no lugar do servidor."""
    destino = pathlib.Path(destino)
    (destino / "api/modulo").mkdir(parents=True, exist_ok=True)
    for a in app.WEB.iterdir():
        if a.is_file():
            shutil.copy(a, destino / a.name)
    for tipo in ("js", "css"):
        (destino / f"telas.{tipo}").write_text("\n".join(a.read_text(encoding="utf-8") for a in sorted((app.WEB / "telas").glob(f"*.{tipo}"))), encoding="utf-8")
    shutil.copy(RAIZ / "scripts/demo/demo.js", destino / "demo.js")
    pagina = (destino / "index.html").read_text(encoding="utf-8")
    for antes, depois in (("<title>Caderneta</title>", '<title>Caderneta: demonstração</title>\n<meta name="description" content="SGA e Canvas da PUC Minas num lugar só. Demonstração com dados inventados.">'),
                          ("<header>", (RAIZ / "scripts/demo/faixa.html").read_text(encoding="utf-8") + "<header>"),
                          ('<script src="regras.js">', '<script src="demo.js"></script>\n<script src="regras.js">')):
        if pagina.count(antes) != 1:
            raise SystemExit(f"index.html mudou: não achei {antes}")
        pagina = pagina.replace(antes, depois)
    (destino / "index.html").write_text(pagina, encoding="utf-8")
    with tempfile.TemporaryDirectory() as t:
        pasta = pathlib.Path(t)
        preparar(pasta)
        for m in (pasta / "modulos").iterdir():
            shutil.copy(m, destino / "api/modulo" / m.name)
        shutil.copy(pasta / "dados.json", destino / "api/dados.json")
        status = {"fontes": json.loads((pasta / "status.json").read_text(encoding="utf-8")), "modulos": modulos.rotulos(), "janela": "",
                  "rodando": False, "erro": "", "tarefa": "", "baixar": None}
        for nome, conteudo in (("status", status), ("novidades", novidades.ler(pasta)), ("arquivos", {}), ("contas", None)):       # sem contas não há campo de senha
            (destino / "api" / f"{nome}.json").write_text(json.dumps(conteudo, ensure_ascii=False), encoding="utf-8")

class _Calado(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

def servir_arquivos(pasta, porta=0):
    return http.server.ThreadingHTTPServer(("127.0.0.1", porta), functools.partial(_Calado, directory=str(pasta)))

if __name__ == "__main__":
    if len(sys.argv) > 1:
        gerar(sys.argv[1])
        sys.exit(print(f"Demonstração gerada em {sys.argv[1]}"))
    with tempfile.TemporaryDirectory() as t:
        gerar(t)
        s = servir_arquivos(t, 8766)
        print("Demonstração com dados inventados em http://localhost:8766  (Ctrl+C para parar)", flush=True)
        try:
            s.serve_forever()
        except KeyboardInterrupt:
            pass
