"""Linha "Curso - CAMPUS X - SIGLA - TURNO" do cabeçalho das páginas do SGA."""
import re
from ..comum import CAMPI, normalizar, titulo

_LINHA = re.compile(r"^[ \t]*([^\n|:]+?)[ \t]+-[ \t]+([^\n|]+?)[ \t]+-[ \t]+([A-Z]{2,4})[ \t]+-[ \t]+(MANH[AÃ]|TARDE|NOITE|INTEGRAL)\b", re.M)

def extrair(texto: str) -> str:
    """Só a parte do curso: o cabeçalho traz também nome e matrícula, que não são guardados."""
    m = _LINHA.search(texto)
    if not m:
        raise ValueError("Não achei curso, campus e turno no cabeçalho do SGA")
    return " - ".join(m.groups())

def parse(texto: str) -> dict:
    curso, unidade, sigla, turno = _LINHA.match(extrair(texto)).groups()
    campus = CAMPI.get(sigla) or titulo(re.sub(r"^CAMPUS\s+", "", unidade.strip(), flags=re.I))
    return {"curso": curso.strip(), "campus": campus, "turno": normalizar(turno)}
