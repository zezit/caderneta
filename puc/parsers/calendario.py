"""Datas oficiais: o PDF do calendário acadêmico e a página "Calendário de Matrícula" do Canvas."""
import datetime
import html
import pathlib
import re
from ..comum import texto_simples

_DATA = r"\d{1,2}[º°]?/\d{1,2}(?:/\d{4})?"
_PERIODO = re.compile(rf"(?:De\s+)?({_DATA})\s+a\s+({_DATA})|({_DATA})")
_LINHAS = {"aulas_inicio": "Início das aulas", "aulas_fim_18": "Término das aulas veteranos – 18 semanas",
           "aulas_fim_20": "Término das aulas veteranos – 20 semanas", "plano": "Solicitação do Plano de Estudo",
           "formatura": "Requerimento de formatura", "colacao": "Período de realização das Colações de Grau"}

def _data(texto, ano=None):
    partes = [int(p) for p in re.sub("[º°]", "", texto).split("/")]
    if len(partes) == 2 and ano is None:
        raise ValueError(f"Data sem ano: {texto}")
    return datetime.date(partes[2] if len(partes) == 3 else ano, partes[1], partes[0])

def periodo(inicio, fim) -> list:
    """O ano do início pode faltar: é o do fim, ou o anterior quando o período vira o ano."""
    f = _data(fim)
    i = _data(inicio, f.year)
    if i > f:
        i = i.replace(year=f.year - 1)
    return [i.isoformat(), f.isoformat()]

def academico(texto: str) -> dict:
    ano = re.search(r"Para o 1º semestre (\d{4})\s+Para o 2º semestre \1", texto)
    if not ano:
        raise ValueError("Isto não é o calendário acadêmico (semestres não encontrados)")
    semestres = [{}, {}]
    for chave, rotulo in _LINHAS.items():
        linhas = [l for l in texto.splitlines() if rotulo in l]
        if len(linhas) != 1:
            raise ValueError(f"Calendário: esperava uma linha \"{rotulo}\", achei {len(linhas)}")
        achados = _PERIODO.findall(linhas[0].split(rotulo, 1)[1])
        if len(achados) != 2:
            raise ValueError(f"Calendário: não entendi as datas de \"{rotulo}\"")
        for destino, (i, f, unica) in zip(semestres, achados):
            destino[chave] = _data(unica).isoformat() if unica else periodo(i, f)
    dispensa = re.search(r"Dispensa de disciplina .*?(\d+) dias após o início das aulas", texto)
    if dispensa:
        for s in semestres:
            s["dispensa_ate"] = (datetime.date.fromisoformat(s["aulas_inicio"]) + datetime.timedelta(int(dispensa[1]))).isoformat()
    return {f"{ano[1]}/{n}": s for n, s in enumerate(semestres, 1)}

def parse(caminho) -> dict:
    return academico(texto_simples(caminho))

def matricula(pagina: str) -> dict:
    texto = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", pagina)).split())
    semestre = re.search(r"([12])\s*[º°]\s*semestre de (\d{4})", texto)
    plano = re.search(rf"({_DATA}) a ({_DATA}) - Solicitação do plano de estudos", texto)
    alteracao = re.search(rf"({_DATA}) a ({_DATA}) - Matrícula fora do prazo ou alteração", texto)
    if not (semestre and plano and alteracao):
        raise ValueError("A página de matrícula mudou de formato")
    return {"semestre": f"{semestre[2]}/{semestre[1]}", "plano": periodo(*plano.groups()), "alteracao": periodo(*alteracao.groups())}

def parse_matricula(caminho) -> dict:
    return matricula(pathlib.Path(caminho).read_text(encoding="utf-8"))
