"""O que apareceu ou mudou desde a última vez que o app viu cada coisa, em data/novidades.json: a mais nova primeiro.

itens     as novidades: chave, tipo, titulo, curso, detalhe, tela, item (o que a tela precisa para abri-la), mudou (falso = nova),
          antes (o detalhe anterior), sistema e quando (o momento da atualização que a viu, igual para todas da mesma atualização)
chegando  as da atualização em andamento: viram itens no fim dela ou, se o app fechar no meio, no começo da próxima
vistas    {integração: {chave: detalhe}}: tudo que já apareceu, para que uma parte que fecha e reabre não volte como nova"""
import json
import pathlib
from . import sync

MAXIMO = 300

def comparar(vistas: dict, agora: dict) -> list:
    """Chave nunca vista ou detalhe diferente. O que sumiu não é novidade.
    Com `avanca`, o detalhe é uma data que só conta indo para a frente: conversa antiga que volta à lista não é mensagem nova."""
    ultima, r = max(vistas.values(), default=""), []
    for c, n in agora.items():
        antes = vistas.get(c)
        if (n["detalhe"] > (ultima if antes is None else antes)) if n.get("avanca") else n["detalhe"] != antes:
            r.append({**{k: v for k, v in n.items() if k != "avanca"}, "chave": c, "mudou": antes is not None, "antes": antes})
    return r

def _tudo(dados) -> dict:
    try:
        lido = json.loads((pathlib.Path(dados) / "novidades.json").read_text(encoding="utf-8"))
        return {"itens": lido["itens"], "chegando": lido.get("chegando", []), "vistas": lido.get("vistas", {})}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"itens": [], "chegando": [], "vistas": {}}

def _gravar(dados, tudo):
    sync.gravar(pathlib.Path(dados) / "novidades.json", tudo)

def ler(dados) -> dict:
    return {"itens": _tudo(dados)["itens"]}

def _cortar(itens) -> list:
    """Passou do máximo: saem primeiro os materiais mais antigos, que são muitos e estão na tela deles."""
    sobra = len(itens) - MAXIMO
    fora = [i for i in reversed(range(len(itens))) if itens[i].get("tela") == "materiais"][:max(0, sobra)]
    return [n for i, n in enumerate(itens) if i not in set(fora)][:MAXIMO]

def guardar(dados, novas):
    if novas:
        tudo = _tudo(dados)
        _gravar(dados, {**tudo, "itens": _cortar(novas + tudo["itens"])})

def registrar(dados, nome, antes: dict, agora: dict, **comum):
    """`antes` é a cópia anterior montada pelo código de hoje: mudança no programa não vira novidade."""
    tudo = _tudo(dados)
    vistas = {**tudo["vistas"].get(nome, {}), **{c: n["detalhe"] for c, n in antes.items()}}
    tudo["chegando"] += [{**n, **comum} for n in comparar(vistas, agora)]
    tudo["vistas"][nome] = {**vistas, **{c: n["detalhe"] for c, n in agora.items()}}
    _gravar(dados, tudo)

def publicar(dados):
    tudo = _tudo(dados)
    if tudo["chegando"]:
        _gravar(dados, {**tudo, "itens": _cortar(tudo["chegando"] + tudo["itens"]), "chegando": []})

def esquecer(dados, sistema, nomes=()):
    """A conta deste sistema mudou: as novidades dela saem, as do outro ficam."""
    if (pathlib.Path(dados) / "novidades.json").exists():
        tudo = _tudo(dados)
        _gravar(dados, {**{k: [n for n in tudo[k] if n["sistema"] != sistema] for k in ("itens", "chegando")},
                        "vistas": {n: v for n, v in tudo["vistas"].items() if n not in nomes}})
