"""Grade de horários em PDF publicada no Canvas (uma tabela por período)."""
import re
import pdfplumber
from ..comum import normalizar, ordenar

_DIAS = {"SEGUNDA": "seg", "TERCA": "ter", "QUARTA": "qua", "QUINTA": "qui", "SEXTA": "sex", "SABADO": "sab"}
_TURMA = r"\d{3,4}\.\d\.\d\d-[0-9X]"

def turmas_das_tabelas(tabelas) -> list:
    achadas = {}
    for tabela in tabelas:
        dias = None
        for linha in tabela:
            if not linha or not linha[0]:
                continue
            if linha[0] == "Horário":
                dias = {i: _DIAS[n] for i, d in enumerate(linha)
                        if d and (n := normalizar(d).split("-")[0]) in _DIAS}
                continue
            if not dias:
                continue
            inicio = linha[0].split("\n")[0].strip()
            for i, dia in dias.items():
                celula = (linha[i] or "") if i < len(linha) else ""
                for parte in re.split(rf"(?=\b{_TURMA}-)", " ".join(celula.split())):
                    if m := re.match(rf"({_TURMA})-(.+)", parte.strip()):
                        t = achadas.setdefault(m[1], {"turma": m[1], "nome": m[2].strip(), "slots": []})
                        t["slots"].append([dia, inicio])
    for t in achadas.values():
        t["slots"] = ordenar(t["slots"])
    return list(achadas.values())

def parse(caminho) -> list:
    with pdfplumber.open(caminho) as pdf:
        r = turmas_das_tabelas([t for p in pdf.pages for t in p.extract_tables()])
    if not r:
        raise ValueError(f"Nenhuma turma lida em {caminho}")
    return r
