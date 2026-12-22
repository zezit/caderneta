"""Aulas e faltas das disciplinas em curso, lidas do site do SGA. A tela é Notas e faltas, junto com as notas do Canvas."""
from decimal import Decimal
from ..comum import normalizar, titulo
from ..parsers import nota_frequencia as leitor

SISTEMA, TITULO, ORIGEM = "sga", "Faltas", "SGA, frequência das disciplinas em curso"
LISTA = "disciplinas"
_PAGINAS = "/sgaaluno4/SilverStream/Pages"

def _chave(d):
    return f"{d['seq']}-{d['ano']}-{d['semestre']}"

def coletar(sga):
    def abrir():
        trecho = leitor.recortar_pagina(sga.html(f"{_PAGINAS}/pgAln_NotaFrequencia2.html"))
        return trecho, leitor.disciplinas(trecho)
    try:
        trecho, lista = abrir()
    except ValueError:
        lista = []
    if not lista:           # a primeira visita às vezes vem incompleta
        trecho, lista = abrir()
    return {"pagina": trecho, "faltas": {
        _chave(d): leitor.recortar_faltas(sga.html(f"{_PAGINAS}/pgAln_Faltas.html?prSeqTurma={d['seq']}&prAno={d['ano']}&prSem={d['semestre']}"))
        for d in lista if d["faltas"] and d["seq"]}}

def _br(n):
    return f"{n:.2f}".replace(".", ",")

def _disciplina(d, trecho):
    datas = sorted(leitor.datas(trecho), key=lambda f: (f["data"], f["hora"])) if trecho else []
    avisos = []
    if d["faltas"] and not trecho:
        avisos.append("O SGA não abriu a lista de datas das faltas desta disciplina.")
    elif (listadas := sum(f["faltas"] for f in datas)) != d["faltas"]:
        avisos.append(f"As datas listadas somam {listadas}, mas as faltas no SGA são {d['faltas']}.")
    conta = Decimal(100 * d["faltas"]) / d["aulas"] if d["aulas"] else d["percentual"]
    if abs(conta - d["percentual"]) > Decimal("0.1"):
        avisos.append(f"O SGA mostra {_br(d['percentual'])}% de faltas, mas {d['faltas']} em {d['aulas']} aulas dá {_br(conta)}%.")
    return {"nome": titulo(d["nome"]), "turma": d["turma"], "ano": int(d["ano"]) if d["ano"] else None,
            "semestre": int(d["semestre"]) if d["semestre"] else None, "aulas": d["aulas"], "faltas": d["faltas"],
            "percentual": float(d["percentual"]), "datas": datas, "avisos": avisos}

def montar(bruto):
    lista = sorted(leitor.disciplinas(bruto["pagina"]), key=lambda d: (normalizar(d["nome"]), d["turma"]))
    return {"disciplinas": [_disciplina(d, bruto["faltas"].get(_chave(d)) if d["seq"] else None) for d in lista]}

def novidades(resultado) -> dict:
    """O total de faltas de cada disciplina."""
    return {f"falta-{d['turma']}-{d['ano']}-{d['semestre']}": {"tipo": "falta", "titulo": d["nome"], "curso": d["nome"], "detalhe": str(d["faltas"]),
                                                               "tela": "notas", "item": f"{d['turma']} {d['nome']}"}
            for d in resultado["disciplinas"] if d["faltas"]}
