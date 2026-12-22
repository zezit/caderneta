"""Planilha "Grade de horários - Culturas-Filosofias-Cálculos"."""
import re
import zipfile
import xml.etree.ElementTree as ET
from ..comum import CAMPI, normalizar, ordenar

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_COLUNAS = ["TURMA", "DISCIPLINA", "CURSO", "UNIDADE", "CH", "TURNO", "DIA SEMANA", "HORARIO"]

def _linhas(caminho):
    with zipfile.ZipFile(caminho) as z:
        textos = ["".join(t.text or "" for t in si.iter(_NS + "t"))
                  for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        folha = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    for row in folha.iter(_NS + "row"):
        d = {}
        for c in row.findall(_NS + "c"):
            v = c.find(_NS + "v")
            if v is not None:
                d[re.sub(r"\d", "", c.get("r"))] = (textos[int(v.text)] if c.get("t") == "s" else v.text).strip()
        yield d

def parse(caminho) -> list:
    linhas = _linhas(caminho)
    cabecalho = {normalizar(v): col for col, v in next(linhas, {}).items()}
    if any(c not in cabecalho for c in _COLUNAS):
        raise ValueError("A planilha mudou de formato (colunas esperadas não encontradas)")
    turmas = {}
    for linha in linhas:
        d = {c: linha.get(cabecalho[c], "") for c in _COLUNAS}
        campus = CAMPI.get(d["UNIDADE"].split(" - ")[-1])
        if not campus or not d["TURMA"] or not d["HORARIO"]:
            continue
        codigo = str(int(float(d["TURMA"])))
        chave = (d["DISCIPLINA"], campus, codigo, d["CURSO"])
        t = turmas.setdefault(chave, {"nome": d["DISCIPLINA"], "horas": int(float(d["CH"])), "campus": campus,
                                      "turno": d["TURNO"], "turma": f"{codigo[:-3]}.{codigo[-3]}",
                                      "curso": d["CURSO"], "slots": []})
        minutos = round(float(d["HORARIO"]) * 1440)
        t["slots"].append([normalizar(d["DIA SEMANA"])[:3].lower(), f"{minutos // 60:02d}:{minutos % 60:02d}"])
    for t in turmas.values():
        t["slots"] = ordenar(t["slots"])
    if not turmas:
        raise ValueError("A planilha não tem turmas legíveis")
    return list(turmas.values())
