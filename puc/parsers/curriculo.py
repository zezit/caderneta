"""Relatório "Definição de Currículo" do SGA (PDF)."""
import re
import pdfplumber
from ..comum import normalizar, titulo

_SECOES = {"Disciplinas do Curriculo": "cursadas", "Disciplinas Equivalentes": "cursadas",
           "Disciplinas Extra-Curriculo": "extras", "Disciplinas em Curso": "em_curso",
           "Disciplinas a Cursar": "a_cursar", "Atividades complementares": None}
_FEITA = re.compile(r"^\s*(\d\.\d{3}/\d)\s+(\d{5})\s+(.+?)\s+(\d+)\s+(\d+)\s+\d+(?:\s+(?:Não|Sim))?\s*$")
_EM_CURSO = re.compile(r"^\s*(\d{5})\s+(.+?)\s+(\d+)\s+\d+\s+(?:Não|Sim)\s*$")
_A_CURSAR = re.compile(r"^\s*(\d{5})\s+(.+?)\s+(\d+)\s+\d+\s+(\d+)\s*$")
_CARA_DE_LINHA = {"cursadas": re.compile(r"^\s*\d\.\d{3}/\d\s"), "extras": re.compile(r"^\s*\d\.\d{3}/\d\s"),
                  "em_curso": re.compile(r"^\s*\d{5}\s"), "a_cursar": re.compile(r"^\s*\d{5}\s")}
_CODIGO = re.compile(r"(?<![\d(])\d{5}(?![\d)])")
_RESTO_DO_NOME = re.compile(r"^\s+([A-ZÀ-Ü(][^0-9]*?)\s*$")

def texto_pdf(caminho) -> str:
    with pdfplumber.open(caminho) as pdf:
        return "\n".join(p.extract_text(layout=True) or "" for p in pdf.pages)

def _numero(padrao, texto, nome):
    m = re.search(padrao, texto)
    if not m:
        raise ValueError(f"Relatório sem o campo: {nome}")
    return m.group(1)

def _opcional(padrao, texto):
    m = re.search(padrao, texto)
    return m.group(1).strip() if m else ""

def curso_de(texto: str) -> str:
    return _opcional(r"Curso:[ \t]*(.+?)[ \t]{2,}Turno:", texto)

def parse(texto: str) -> dict:
    if not any(s in texto for s in ("Disciplinas do Curriculo", "Disciplinas em Curso", "Disciplinas a Cursar")):
        raise ValueError("Isto não é o relatório de Definição Curricular")
    r = {"cursadas": [], "extras": [], "em_curso": [], "a_cursar": [],
         "curso": curso_de(texto),
         "turno": normalizar(_opcional(r"Turno:[ \t]*(\S+)", texto)),
         "horas_aluno": int(_opcional(r"Carga-horária do Aluno:\s*(\d+)", texto) or 0),
         "optativas_feitas": int(_opcional(r"Carga Horaria Optativa:\s*(\d+)", texto) or 0),
         "curriculo": _numero(r"Curriculo:.*?\((\d+)\)", texto, "currículo"),
         "horas_curso": int(_numero(r"Carga-horária do Curso:\s*(\d+)", texto, "carga do curso")),
         "acg_exigidas": int(_numero(r"Mínimo de horas exigidas:\s*(\d+):", texto, "horas complementares")),
         "acg_feitas": int(_numero(r"Total de horas cumpridas:\s*(\d+):", texto, "horas cumpridas"))}
    secao = ultima = None
    suspeitas = set()           # seções com código de disciplina em linha que não virou item
    for linha in texto.split("\n"):
        nova = next((v for k, v in _SECOES.items() if linha.strip().startswith(k)), False)
        if nova is not False:
            secao, ultima = nova, None
            continue
        if not secao or not linha.strip():
            continue
        item = None
        if secao in ("cursadas", "extras") and (m := _FEITA.match(linha)):
            item = {"codigo": m[2], "sem": m[1].replace(".", ""), "nome": m[3], "nota": int(m[4]), "horas": int(m[5])}
        elif secao == "em_curso" and (m := _EM_CURSO.match(linha)):
            item = {"codigo": m[1], "nome": m[2], "horas": int(m[3])}
        elif secao == "a_cursar" and (m := _A_CURSAR.match(linha)):
            item = {"codigo": m[1], "nome": m[2], "horas": int(m[3]), "periodo": int(m[4])}
        if not item and _CODIGO.search(linha) and "Equivalente -" not in linha:
            suspeitas.add(secao)
        if item:
            r[secao].append(item)
            ultima = item
        elif _CARA_DE_LINHA[secao].match(linha):
            raise ValueError(f"Linha do relatório que não entendi, na seção {secao.replace('_', ' ')}")
        elif ultima and (m := _RESTO_DO_NOME.match(linha)) and not m[1].startswith(("Continua", "Curso:", "Curriculo:")):
            ultima["nome"] += " " + m[1]
        else:
            ultima = None
    for lista in ("cursadas", "extras", "em_curso", "a_cursar"):
        for item in r[lista]:
            item["nome"] = titulo(re.sub(r"\s*\((?:Virtual|Semipresencial)\)", "", item["nome"]))
    # no primeiro período não há cursadas e no último não há a cursar; o que não pode é a lista
    # sair vazia com códigos sobrando, ou a seção "a cursar" sumir sem nada em curso
    if (any(not r[s] for s in suspeitas) or not any(r[s] for s in ("cursadas", "em_curso", "a_cursar"))
            or ("Disciplinas a Cursar" not in texto and not r["em_curso"])):
        raise ValueError("Relatório sem disciplinas legíveis")
    return r
