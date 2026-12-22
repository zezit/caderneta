"""Páginas pgAln_NotaFrequencia2 (total de aulas e faltas) e pgAln_Faltas (datas das faltas) do SGA. As notas vêm do Canvas."""
import datetime
import re
from decimal import Decimal
from html.parser import HTMLParser

MARCA = "Disciplinas em Curso"                  # título da página: sem ele, a página é outra
_RESUMO, _FALTA = "smc-sgagrad-agrupamento-primario", "smc-sgagrad-grid-linha"
_COLUNAS_FALTAS = "Nº de Aulas Nº de Faltas Situação Data da Aula Hora Pedido"
_NUMERO = r"\d+(?:\.\d+)?"

class _Tabelas(HTMLParser):
    """Só as tabelas das classes pedidas: [{linhas: [{celulas, link}]}]."""
    def __init__(self, classes):
        super().__init__(convert_charrefs=True)
        self.classes, self.tabelas, self.pilha = classes, [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "table":
            serve = any(c in classes for c in self.classes)
            self.pilha.append({"linhas": []} if serve else None)
            if serve:
                self.tabelas.append(self.pilha[-1])
        atual = self.pilha[-1] if self.pilha else None
        if not atual:
            return
        if tag == "tr":
            atual["linhas"].append({"celulas": [], "link": ""})
        elif tag == "td" and atual["linhas"]:
            atual["linhas"][-1]["celulas"].append("")
        elif tag == "a" and atual["linhas"] and (a.get("href") or "").startswith("javascript:"):
            atual["linhas"][-1]["link"] = a["href"]

    def handle_endtag(self, tag):
        if tag == "table" and self.pilha:
            self.pilha.pop()

    def handle_data(self, data):
        atual = self.pilha[-1] if self.pilha else None
        if atual and atual["linhas"] and atual["linhas"][-1]["celulas"]:
            atual["linhas"][-1]["celulas"][-1] += data

def _tabelas(html, *classes):
    leitor = _Tabelas(classes)
    leitor.feed(html)
    leitor.close()
    for t in leitor.tabelas:
        for l in t["linhas"]:
            l["celulas"] = [" ".join(c.split()) for c in l["celulas"]]
        t["linhas"] = [l for l in t["linhas"] if l["celulas"]]
    return leitor.tabelas

def _achar(padrao, texto, erro):
    m = re.fullmatch(padrao, texto)
    if not m:
        raise ValueError(f"{erro}: “{texto[:60]}”")
    return m

def _data(texto, formato="%d/%m/%Y", saida="%Y-%m-%d"):
    try:
        return datetime.datetime.strptime(texto, formato).strftime(saida)
    except ValueError:
        raise ValueError(f"Data que não conheço no SGA: “{texto[:40]}”") from None

# ---------- recortes: o que vai para a cópia bruta, sem nome, matrícula e código de pessoa ----------

def recortar_pagina(html: str) -> str:
    """Só o cabeçalho de cada disciplina: nome, turma, aulas e faltas. Sem disciplina nenhuma (férias), só o título da página."""
    if MARCA not in " ".join(html.split()):
        raise ValueError("A página de faltas do SGA mudou ou não abriu")
    inicios = [m.start() for m in re.finditer(rf'<table\b[^>]*\b{_RESUMO}\b', html)]
    if not inicios and re.search(r'class="TurmaSGA"', html):
        raise ValueError("A página de faltas do SGA veio incompleta")
    trechos = [html[i:html.find("</table>", i) + len("</table>")] for i in inicios]
    if not all(trechos):
        raise ValueError("A página de faltas do SGA veio incompleta")
    return "\n".join(trechos) or MARCA

def recortar_faltas(html: str) -> str:
    """Só o cabeçalho e as linhas de falta. A observação de cada falta fica de fora."""
    titulo = re.search(r"Nº\s+de\s+Aulas", html)
    if not titulo:
        raise ValueError("A lista de datas das faltas do SGA mudou ou não abriu")
    inicio = html.rfind("<table", 0, titulo.start())
    fim = re.search(r'<table\b[^>]*\bsmc-sgagrad-legenda\b', html[titulo.start():])
    trecho = html[max(inicio, 0):titulo.start() + fim.start() if fim else len(html)]
    return re.sub(r'(?s)<div\b[^>]*\bid="divOBS_.*?</tbody>', "</td></tr></tbody>", trecho)

# ---------- leitura ----------

def _resumo(tabela):
    if len(tabela["linhas"]) != 1 or len(tabela["linhas"][0]["celulas"]) < 3:
        raise ValueError("O cabeçalho de uma disciplina mudou no SGA")
    l = tabela["linhas"][0]
    nome = _achar(r"(.+) - (\d{4}\.\d\.\d\d)", l["celulas"][0], "Nome e turma em formato que não conheço")
    aulas = _achar(r"(\d+) ?aula\(s\)", l["celulas"][1], f"Total de aulas de {nome[1]} em formato que não conheço")
    faltas = _achar(rf"(\d+) ?falta\(s\) ?\( ?({_NUMERO}) ?% ?\)", l["celulas"][2], f"Total de faltas de {nome[1]} em formato que não conheço")
    link = _achar(r"javascript:(?:abreFaltas\(\s*(\d+)\s*,\s*(\d{4})\s*,\s*(\d)\s*,.*\)|msgSemFaltas\(.*\));?", l["link"],
                  f"O link das faltas de {nome[1]} mudou no SGA")
    return {"nome": nome[1], "turma": nome[2], "aulas": int(aulas[1]), "faltas": int(faltas[1]), "percentual": Decimal(faltas[2]),
            "seq": link[1], "ano": link[2], "semestre": link[3]}

def disciplinas(trecho: str) -> list:
    """Na ordem da página. `seq`, `ano` e `semestre` só existem quando o SGA oferece a lista de datas."""
    r = [_resumo(t) for t in _tabelas(trecho, _RESUMO)]
    if not r and MARCA not in trecho:
        raise ValueError("A página de faltas do SGA mudou ou não abriu")
    return r

def datas(trecho: str) -> list:
    texto = " ".join(re.sub(r"<[^>]+>", " ", trecho).split())
    if not texto.startswith(_COLUNAS_FALTAS):
        raise ValueError("As colunas da lista de datas das faltas mudaram no SGA")
    r = []
    for t in _tabelas(trecho, _FALTA):
        celulas = t["linhas"][0]["celulas"] if t["linhas"] else []
        if len(celulas) < 6 or not (celulas[0].isdecimal() and celulas[1].isdecimal()):
            raise ValueError("Linha da lista de datas das faltas em formato que não conheço")
        r.append({"data": _data(celulas[3]), "hora": _data(celulas[4], "%H:%M", "%H:%M"), "aulas": int(celulas[0]),
                  "faltas": int(celulas[1]), "situacao": celulas[2] or None, "pedido": celulas[5] or None})
    return r
