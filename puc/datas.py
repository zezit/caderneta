"""Calendário do próximo semestre, só com datas publicadas. O que não foi publicado fica nulo."""
import datetime

def seguinte(semestre: str) -> str:
    ano, n = semestre.split("/")
    return f"{ano}/2" if n == "1" else f"{int(ano) + 1}/1"

def pelo_dia(hoje: datetime.date) -> str:
    """Semestre em que se matricular quando o Canvas não diz: vira em abril e em outubro."""
    return f"{hoje.year}/1" if hoje.month <= 3 else f"{hoje.year}/2" if hoje.month <= 9 else f"{hoje.year + 1}/1"

def _br(iso):
    return f"{iso[8:]}/{iso[5:7]}"

def montar(academico, matricula, hoje: str, semanas=20) -> dict:
    semestre = matricula["semestre"] if matricula else pelo_dia(datetime.date.fromisoformat(hoje))
    s = (academico or {}).get(semestre, {})
    m = matricula or {}
    plano = m.get("plano") or s.get("plano")
    alteracao = m.get("alteracao")
    eventos = [(plano, "Solicitação do plano de estudos"), (alteracao, "Alteração"), (s.get("aulas_inicio"), "Começam as aulas"),
               (s.get("dispensa_ate"), "Pedido de dispensa de disciplina"), (s.get("formatura"), "Requerimento de formatura"),
               (s.get(f"aulas_fim_{semanas}"), "Terminam as aulas"), (s.get("colacao"), "Colações de grau")]
    linhas = []
    for quando, nome in eventos:
        if isinstance(quando, list):
            linhas.append((quando[0], f"{_br(quando[0])} a {_br(quando[1])}", nome))
        elif quando:
            linhas.append((quando, f"até {_br(quando)}" if nome.startswith("Pedido") else _br(quando), nome))
    aviso = ""
    if m.get("plano") and s.get("plano") and m["plano"] != s["plano"]:
        aviso = "O Canvas e o calendário da PUC dão datas diferentes para o plano de estudos. Vale confirmar no SGA."
    dois = [semestre, seguinte(semestre)]
    return {"semestres": dois,
            "formatura": [f"{'agosto' if x.endswith('/1') else 'dezembro'} de {x[:4]}" for x in dois],
            "plano_fim": plano[1] if plano else None,
            "alteracao_inicio": _br(alteracao[0]) if alteracao else None,
            "eventos": [[t, nome] for _, t, nome in sorted(linhas)], "aviso": aviso}
