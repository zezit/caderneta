"""Frame PmTurmas.html da tela de plano de estudos do SGA."""
import re
from html.parser import HTMLParser
from ..comum import DIAS, ordenar

# (turno, aula) -> início, como na grade semanal do próprio SGA.
_HORAS = {**{("1", str(i)): h for i, h in enumerate(["07:00", "07:50", "08:50", "09:40", "10:40", "11:30", "12:20"], 1)},
          ("2", "1"): "13:30", ("2", "2"): "14:20", ("2", "3"): "15:20", ("2", "4"): "16:10",
          ("2", "5"): "17:10", ("2", "6"): "18:00", ("3", "1"): "19:00", ("3", "2"): "19:50",
          ("3", "3"): "20:50", ("3", "4"): "21:40"}
_DIA = dict(zip("234567", DIAS))

def limite(texto: str) -> int:
    """Carga máxima por semestre, do quadro ao lado das turmas (ou o número já extraído)."""
    limpo = " ".join(re.sub(r"<[^>]+>", " ", texto).split())
    m = re.fullmatch(r"\d+", limpo) or re.search(r"Carga-Hor[aá]ria m[aá]xima permitida:\s*(\d+)", limpo)
    if not m:
        raise ValueError("O SGA não mostrou a carga máxima do semestre")
    return int(m[m.lastindex or 0])

def slots(codigo: str) -> list:
    """Blocos de 4 dígitos: tipo, turno, dia (2=seg), aula. Bloco desconhecido é erro, não turma sem horário."""
    r = []
    for i in range(0, len(codigo), 4):
        b = codigo[i:i + 4]
        if len(b) < 4 or b[2] not in _DIA or (b[1], b[3]) not in _HORAS:
            raise ValueError(f"Horário que não conheço no SGA: {codigo}")
        r.append([_DIA[b[2]], _HORAS[(b[1], b[3])]])
    return ordenar(r)

class _Leitor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.turmas, self.nome, self.opt, self.capturando = [], "", False, None
        self.texto = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classe = a.get("class") or ""
        if "smc-sgagrad-disciplina" in classe:
            self.capturando, self.texto = "nome", ""
        elif "smc-sgagrad-agrupamento-periodo" in classe:
            self.opt = False
        if "mensagemOptativas" in (a.get("href") or ""):
            self.opt = True
        m = re.match(r"mouseOver\('\d+',\s*'(\d*)'", a.get("onmouseover") or "")
        if m and self.turmas:
            try:
                self.turmas[-1].update(slots=slots(m[1]), sem_horario=not m[1])
            except ValueError:                  # a turma fica, sem horário e com aviso
                self.turmas[-1].update(slots=[], sem_horario=True, ilegivel=m[1])

    def handle_endtag(self, tag):
        if self.capturando and tag == "span":
            self.nome, self.capturando = " ".join(self.texto.split()), None

    def handle_data(self, data):
        if self.capturando:
            self.texto += data
        elif m := re.search(r"Turma (\d{4}\.\d\.\d\d)", data):
            self.turmas.append({"nome": self.nome, "turma": m[1], "opt": self.opt, "slots": [], "sem_horario": True})

def parse(html: str) -> list:
    leitor = _Leitor()
    leitor.feed(html)
    if not leitor.turmas:
        raise ValueError("A tela do SGA não tem turmas (período de solicitação fechado?)")
    return leitor.turmas
