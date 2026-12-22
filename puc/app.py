"""Liga coletores, parsers e montagem à pasta do projeto."""
import json
import os
import pathlib
import shutil
from playwright.sync_api import sync_playwright
from . import arquivos, build, integracoes, modulos, novidades, sync
from .contas import ler_env
from .sync import ErroColeta
from .collect.canvas import Canvas
from .collect.sga import SGA
from .parsers import aluno, calendario, curriculo, grade_pdf, humanidades, optativas, perfil, sga_turmas

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PASTA = pathlib.Path(os.environ.get("CADERNETA_PASTA") or RAIZ)       # no Docker, dados e login ficam num volume
DADOS, CONFIG, WEB, ENV = PASTA / "data", RAIZ / "config", RAIZ / "web", PASTA / ".env"

PARSERS = {
    "aluno": aluno.parse,
    "optativas": optativas.parse,
    "calendario": calendario.parse,
    "matricula": calendario.parse_matricula,
    "limite": lambda c: sga_turmas.limite(pathlib.Path(c).read_text(encoding="utf-8")),
    "perfil": lambda c: perfil.parse(pathlib.Path(c).read_text(encoding="utf-8")),
    "curriculo": lambda c: curriculo.parse(curriculo.texto_pdf(c)),
    "sga_turmas": lambda c: sga_turmas.parse(pathlib.Path(c).read_text(encoding="utf-8")),
    "grade_coreu": grade_pdf.parse,
    "humanidades": humanidades.parse,
}

def montar(brutos) -> dict:
    if not brutos["curriculo"] or not brutos["sga_turmas"]:
        raise ValueError("Faltam o currículo ou as turmas do SGA: nenhum dado foi montado")
    return build.montar(brutos["curriculo"], brutos["sga_turmas"], brutos["grade_coreu"] or [],
                        brutos["humanidades"] or [], build.carregar_config(CONFIG, DADOS / "ajustes.json"),
                        perfil=brutos.get("perfil"), cargas=brutos.get("optativas"), aluno=brutos.get("aluno"),
                        calendario=brutos.get("calendario"), matricula=brutos.get("matricula"), limite=brutos.get("limite"))

def gerar(dados) -> bytes:
    """O que `remontar` gravaria, sem gravar: serve para conferir que a leitura se repete."""
    return json.dumps([montar(sync.ler_brutos(dados, PARSERS)), modulos.gerar(dados)], ensure_ascii=False).encode()

def perfil_atual(dados) -> dict:
    """Para o Canvas, que precisa saber curso, campus e turno com a coleta ainda em andamento."""
    def ler(fonte):
        for pasta in ("novo", "raw"):
            caminho = dados / pasta / sync.ARQUIVOS[fonte]
            if caminho.exists():
                try:
                    return PARSERS[fonte](caminho)
                except Exception:
                    pass
    ajustes = build.carregar_config(CONFIG, dados / "ajustes.json")["ajustes"]
    return build.perfil_de(ler("perfil"), ler("curriculo"), ajustes)

def _guardar_modulos(dados, sistema):
    """Outra conta não herda avisos, notas, faltas ou arquivos da anterior: saem da tela e ficam guardados."""
    nomes = [n for n, m in integracoes.todas().items() if m.SISTEMA == sistema]
    mover = [p for n in nomes for p in (f"brutos/{n}.json", f"modulos/{n}.json") if (dados / p).exists()]
    if sistema == "canvas" and (dados / "arquivos").exists():
        mover.append("arquivos")
    if mover:                                     # sem nada novo, o que já estava guardado fica
        destino = dados / f"modulos-anteriores-{sistema}"
        shutil.rmtree(destino, ignore_errors=True)
        for p in mover:
            (destino / p).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            (dados / p).replace(destino / p)
    if (dados / "status.json").exists():
        sync.gravar(dados / "status.json", {f: s for f, s in sync.ler_status(dados).items() if f not in nomes})
    novidades.esquecer(dados, sistema, nomes)

def ao_salvar(dados, novos, trocou):
    """Senha digitada libera nova tentativa. Outro usuário não herda sessão nem dados de quem veio antes."""
    for sistema in ("sga", "canvas"):
        if novos.get(f"{sistema}_senha") or sistema in trocou:
            (dados / f"recusa_{sistema}").unlink(missing_ok=True)
    if trocou:
        shutil.rmtree(dados / "perfil", ignore_errors=True)
    if "canvas" in trocou:
        (dados / "raw" / sync.ARQUIVOS["aluno"]).unlink(missing_ok=True)
        _guardar_modulos(dados, "canvas")
    if "sga" in trocou:
        _guardar_modulos(dados, "sga")
    if "sga" in trocou and ((dados / "dados.json").exists() or (dados / "raw").exists()):
        anterior = dados / "conta-anterior"       # guardado, não apagado
        shutil.rmtree(anterior, ignore_errors=True)
        anterior.mkdir(mode=0o700)
        for nome in ("raw", "dados.json", "status.json", "ajustes.json"):
            if (dados / nome).exists():
                (dados / nome).replace(anterior / nome)

def abrir_navegador(playwright, visivel=False):
    contexto = playwright.chromium.launch_persistent_context(DADOS / "perfil", headless=not visivel)
    # qualquer "confirma?" do SGA é recusado
    contexto.on("page", lambda pagina: pagina.on("dialog", lambda d: d.dismiss()))
    return contexto

def atualizar(avisar=lambda fonte, segundos: None, sistemas=("sga", "canvas")) -> dict:
    DADOS.mkdir(mode=0o700, exist_ok=True)
    env = ler_env(ENV)
    with sync_playwright() as p:
        contexto = abrir_navegador(p)
        try:
            sga = SGA(contexto, env, DADOS / "recusa_sga")
            canvas = Canvas(contexto, env, DADOS / "recusa_canvas", lambda: perfil_atual(DADOS))
            coletores = {
                "sga": {"perfil": sga.perfil, "curriculo": sga.curriculo, "sga_turmas": sga.turmas, "limite": sga.limite},
                "canvas": {"grade_coreu": canvas.grade_coreu, "humanidades": canvas.humanidades, "aluno": canvas.aluno,
                           "optativas": canvas.optativas, "calendario": canvas.calendario, "matricula": canvas.matricula}}
            try:
                return sync.rodar(DADOS, {f: c for s in sistemas for f, c in coletores[s].items()}, montar, PARSERS, avisar)
            finally:                    # as integrações não dependem de a matrícula ter dado certo
                modulos.atualizar(DADOS, {s: {"sga": sga, "canvas": canvas}[s] for s in sistemas}, avisar)
        finally:
            contexto.close()

def baixar(ids, avisar) -> list:
    """Arquivos do Canvas pedidos na tela Materiais."""
    DADOS.mkdir(mode=0o700, exist_ok=True)
    with sync_playwright() as p:
        contexto = abrir_navegador(p)
        try:
            return arquivos.baixar(Canvas(contexto, ler_env(ENV), DADOS / "recusa_canvas"), ids, DADOS / "arquivos", avisar)
        finally:
            contexto.close()

def conectar_canvas(limite=300):
    """Abre uma janela para a pessoa terminar o login do Canvas, inclusive a confirmação em duas etapas."""
    DADOS.mkdir(mode=0o700, exist_ok=True)
    env = ler_env(ENV)
    with sync_playwright() as p:
        try:
            contexto = abrir_navegador(p, visivel=True)
        except Exception:
            raise ErroColeta("Não consegui abrir uma janela do navegador neste computador")
        try:
            Canvas(contexto, env).login_na_janela(contexto.new_page(), limite)
            (DADOS / "recusa_canvas").unlink(missing_ok=True)
        finally:
            contexto.close()
