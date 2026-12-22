import re
import unicodedata
import pypdfium2

DIAS = ["seg", "ter", "qua", "qui", "sex", "sab"]
CAMPI = {"PLU": "Lourdes", "PMG": "Coração Eucarístico", "PSG": "São Gabriel",
         "PBR": "Barreiro", "PCO": "Contagem", "PBE": "Betim"}
METRO = set(CAMPI.values())      # dá para assistir aula em qualquer um destes
_MINUSCULAS = {"de", "da", "do", "das", "dos", "e", "em", "para", "a", "o", "ao", "aos", "às"}
_ROMANOS = {"I", "II", "III", "IV"}

def normalizar(s: str) -> str:
    sem = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return " ".join(sem.upper().split())

def eh_reavaliacao(nome: str) -> bool:
    """Só o nome exato, com ou sem o semestre. Ela substitui nota, então não soma com as outras atividades."""
    return bool(re.fullmatch(r"REAVALIACAO( \d{4}/\d)?", normalizar(nome)))

def titulo(s: str) -> str:
    palavras = s.split()
    return " ".join(w if w in _ROMANOS else w.lower() if i and w.lower() in _MINUSCULAS else w.capitalize()
                    for i, w in enumerate(palavras))

def ordenar(slots) -> list:
    return sorted([list(s) for s in {tuple(s) for s in slots}], key=lambda s: (DIAS.index(s[0]), s[1]))

def texto_simples(caminho) -> str:
    """Texto do PDF na ordem das linhas. Bem mais rápido que o pdfplumber, que fica para tabelas e colunas."""
    pdf = pypdfium2.PdfDocument(caminho)
    try:
        return "\n".join(p.get_textpage().get_text_range() for p in pdf).replace("\r", "")
    finally:
        pdf.close()
