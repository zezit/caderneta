"""Oferta da PUC Minas Virtual: a carga de cada turma a distância."""
import re
from ..comum import texto_simples

# "... CH  crédito  turma-dígito"
_LINHA = re.compile(r"\s(\d{2,3})\s+\d+\s+(\d{4}\.\d\.\d\d)-[0-9X]")

def cargas(texto: str) -> dict:
    r = {}
    for horas, turma in _LINHA.findall(texto):
        if r.setdefault(turma, int(horas)) != int(horas):
            raise ValueError(f"A turma {turma} aparece com duas cargas diferentes")
    if not r:
        raise ValueError("O PDF não traz turmas com carga horária")
    return r

def parse(caminho) -> dict:
    return cargas(texto_simples(caminho))
