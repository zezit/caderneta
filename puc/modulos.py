"""Atualiza as integrações, uma a uma. A que falha mantém a última cópia boa e não atrapalha as outras."""
import datetime
import json
import pathlib
import time
from . import integracoes, novidades, sync

def _texto(objeto) -> str:
    return json.dumps(objeto, ensure_ascii=False, sort_keys=True)

def _tinha_itens(dados, nome, lista) -> bool:
    try:
        return bool(json.loads((dados / "modulos" / f"{nome}.json").read_text(encoding="utf-8"))[lista])
    except (OSError, ValueError, KeyError):
        return False

def _novidades(dados, nome, m, resultado, momento):
    """A primeira leitura não gera: seria tudo."""
    anterior = dados / "brutos" / f"{nome}.json"
    if hasattr(m, "novidades") and anterior.exists():
        antes = m.montar(json.loads(anterior.read_text(encoding="utf-8")))
        novidades.registrar(dados, nome, m.novidades(json.loads(_texto(antes))), m.novidades(json.loads(resultado)), sistema=m.SISTEMA, quando=momento)

def atualizar(dados, clientes, avisar=lambda nome, segundos: None, lista=None) -> dict:
    dados = pathlib.Path(dados)
    for pasta in ("brutos", "modulos"):
        (dados / pasta).mkdir(mode=0o700, parents=True, exist_ok=True)
    status, momento = sync.ler_status(dados), datetime.datetime.now().isoformat(timespec="seconds")
    novidades.publicar(dados)                     # as de uma atualização que não chegou ao fim
    for nome, m in (integracoes.todas() if lista is None else lista).items():
        if m.SISTEMA not in clientes:
            continue
        inicio = time.monotonic()
        try:
            bruto = _texto(m.coletar(clientes[m.SISTEMA]))
            resultado = _texto(m.montar(json.loads(bruto)))
            if not json.loads(resultado)[m.LISTA] and _tinha_itens(dados, nome, m.LISTA):       # comum entre semestres
                status[nome] = {"ok": True, "mantida": True, "quando": status.get(nome, {}).get("quando", ""),
                                "mensagem": "A leitura veio vazia, como acontece entre semestres. Ficou a cópia anterior."}
                sync.gravar(dados / "status.json", status)
                avisar(nome, time.monotonic() - inicio)
                continue
            mensagem = ""
            try:
                _novidades(dados, nome, m, resultado, momento)
            except Exception:
                mensagem = "Lido, mas não deu para comparar com a leitura anterior: as novidades desta fonte não saíram."
            for pasta, conteudo in (("brutos", bruto), ("modulos", resultado)):
                provisorio = dados / pasta / f"{nome}.tmp"
                provisorio.write_text(conteudo, encoding="utf-8")
                provisorio.replace(dados / pasta / f"{nome}.json")
            status[nome] = {"ok": True, "quando": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"), "mensagem": mensagem}
        except Exception as e:
            status[nome] = {"ok": False, "quando": status.get(nome, {}).get("quando", ""),
                            "mensagem": (str(e).split("\n")[0][:200] or type(e).__name__)}
        sync.gravar(dados / "status.json", status)
        avisar(nome, time.monotonic() - inicio)
    novidades.publicar(dados)               # de uma vez: quem abrir a tela no meio não vê só um pedaço
    return status

def gerar(dados) -> dict:
    """O que cada cópia bruta guardada produz agora, sem gravar."""
    r = {}
    for nome, m in integracoes.todas().items():
        caminho = pathlib.Path(dados) / "brutos" / f"{nome}.json"
        if caminho.exists():
            r[nome] = m.montar(json.loads(caminho.read_text(encoding="utf-8")))
    return r

def remontar(dados):
    for nome, resultado in gerar(dados).items():
        (pathlib.Path(dados) / "modulos" / f"{nome}.json").write_text(_texto(resultado), encoding="utf-8")

def rotulos() -> dict:
    return {nome: [m.TITULO, m.ORIGEM] for nome, m in integracoes.todas().items()}
