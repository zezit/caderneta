"""Junta as fontes no formato que a interface consome."""
import datetime
import json
import pathlib
import re
from collections import Counter
from . import datas
from .comum import METRO, normalizar, titulo, ordenar

LIMITE_PADRAO = 750        # só vale se a tela do SGA não informar
_CORES = ["violet", "orange", "blue", "green", "pink", "cyan", "amber", "stone"]

def carregar_config(pasta, pessoais=None) -> dict:
    pasta = pathlib.Path(pasta)
    ajustes = json.loads((pasta / "ajustes.json").read_text(encoding="utf-8"))
    if pessoais and pathlib.Path(pessoais).exists():
        ajustes.update(json.loads(pathlib.Path(pessoais).read_text(encoding="utf-8")))
    return {"materias": ajustes.pop("materias", []), "ajustes": ajustes}

def _materias(curriculo, config) -> list:
    por_codigo = {m["codigo"]: m for m in config["materias"]}
    r = []
    for d in curriculo["a_cursar"]:
        if normalizar(d["nome"]).startswith("OPTATIVA "):
            continue
        c = por_codigo.get(d["codigo"]) or {
            "id": f"m{d['codigo']}", "curto": d["nome"], "sigla": d["nome"][:4] + ".",
            "cor": _CORES[len(r) % len(_CORES)], "padroes": [{"re": f"^{re.escape(normalizar(d['nome']))}$"}]}
        r.append({**c, "codigo": d["codigo"], "nome": d["nome"], "horas": d["horas"], "periodo": d["periodo"]})
    return r

def _casar(materias, nome, horas=None):
    n = re.sub(r"\s*\((VIRTUAL|SEMIPRESENCIAL)\)", "", normalizar(nome))
    for m in materias:
        for p in m["padroes"]:
            if re.search(p["re"], n) and (horas is None or "horas" not in p or p["horas"] == horas):
                return m, p
    return None, None

def perfil_de(sga, curriculo, ajustes) -> dict:
    """Curso, campus e turno: o ajuste manual manda, depois o cabeçalho do SGA, depois o currículo."""
    sga, curriculo = sga or {}, curriculo or {}
    return {"curso": ajustes.get("curso_proprio") or sga.get("curso") or curriculo.get("curso", ""),
            "campus": ajustes.get("campus_proprio") or sga.get("campus", ""),
            "turno": ajustes.get("turno") or sga.get("turno") or curriculo.get("turno", "")}

def montar(curriculo, turmas_sga, grade_coreu, humanidades, config, hoje=None, perfil=None, cargas=None, aluno=None,
           calendario=None, matricula=None, limite=None) -> dict:
    if not any(curriculo.get(s) for s in ("cursadas", "em_curso", "a_cursar")):
        raise ValueError("Currículo sem disciplinas: leitura descartada")
    ajustes = config["ajustes"]
    materias = _materias(curriculo, config)
    turmas = []

    def somar(m, turma, campus, curso, slots, etapa, obs="", meia=False):
        if slots:
            turmas.append({"m": m["id"], "turma": turma, "campus": campus, "curso": curso,
                           "slots": ordenar(slots), "etapa": etapa, "obs": obs, "meia": meia})

    perfil = perfil_de(perfil, curriculo, ajustes)
    perfil["campus"] = proprio = perfil["campus"] or "Seu campus"
    curso = perfil["curso"]
    perto = proprio in METRO or proprio == "Seu campus"   # de outra cidade, só valem as turmas de lá
    for t in turmas_sga:
        m, p = _casar(materias, t["nome"])
        if m and not t["opt"]:
            somar(m, t["turma"], proprio, curso, t["slots"], 1, p.get("nota", ""))
    for t in grade_coreu if perto else []:
        m, p = _casar(materias, t["nome"])
        if m and proprio == "Coração Eucarístico" and any(x["m"] == m["id"] and t["turma"].startswith(x["turma"]) for x in turmas):
            continue                     # quem é do Coreu já tem a turma pelo SGA
        if m:
            somar(m, t["turma"], "Coração Eucarístico", curso, t["slots"], 2, p.get("nota", ""))
    for t in humanidades:
        m, p = _casar(materias, t["nome"], t["horas"])
        if not m or (m["horas"] >= 80 and t["horas"] < 80) or not (perto or t["campus"] == proprio):
            continue
        if normalizar(t["curso"]) == normalizar(curso) and any(x["m"] == m["id"] and x["turma"].startswith(t["turma"]) for x in turmas):
            continue
        meia = m["horas"] >= 80 and len(t["slots"]) < 4
        obs = "Planilha mostra só metade das aulas: confirmar com a coordenação" if meia else p.get("nota", "")
        somar(m, t["turma"], t["campus"], t["curso"], t["slots"], 2, obs, meia)

    com_horario = {x["m"] for x in turmas}
    for t in turmas_sga:                   # turma sem horário só quando a matéria não tem nenhuma outra
        m, p = _casar(materias, t["nome"])
        if m and not t["opt"] and t.get("sem_horario") and m["id"] not in com_horario:
            turmas.append({"m": m["id"], "turma": t["turma"], "campus": proprio, "curso": curso, "slots": [],
                           "etapa": 1, "obs": "Sem horário publicado no SGA", "meia": False})

    nomes_optativas = {normalizar(t["nome"]) for t in turmas_sga if t["opt"]}
    # extracurricular que o SGA oferta como optativa do curso pode virar optativa; o ajuste manual acrescenta
    extras = [e for e in curriculo["extras"]
              if normalizar(e["nome"]) in nomes_optativas or e["codigo"] in ajustes["extras_como_optativa"]]
    em_curso_opt = [d for d in curriculo["em_curso"] if normalizar(d["nome"]) in nomes_optativas]
    vagas = [d["horas"] for d in curriculo["a_cursar"] if normalizar(d["nome"]).startswith("OPTATIVA ")]
    creditadas = curriculo.get("optativas_feitas", 0)
    em_curso_horas = sum(d["horas"] for d in em_curso_opt)          # a vaga delas continua em "a cursar"
    total = creditadas + sum(vagas)
    feitas = creditadas + em_curso_horas + sum(d["horas"] for d in extras)
    por_vaga = Counter(vagas).most_common(1)[0][0] if vagas else 80
    ja_fez = {normalizar(d["nome"]) for d in curriculo["cursadas"] + curriculo["em_curso"] + curriculo["extras"]}

    cursadas = [{"sem": d["sem"], "nome": d["nome"], "nota": d["nota"], "horas": d["horas"]}
                for d in curriculo["cursadas"] + extras]
    cursadas += [{"sem": "Em curso", "nome": d["nome"], "nota": None, "horas": d["horas"]} for d in curriculo["em_curso"]]
    eletivas = {}
    for t in turmas_sga:
        if t["opt"] and normalizar(t["nome"]) not in ja_fez:
            e = eletivas.setdefault(normalizar(t["nome"]), {"nome": titulo(t["nome"]), "horas": None, "turmas": []})
            if any(x["turma"] == t["turma"] for x in e["turmas"]):
                continue
            e["turmas"].append({"turma": t["turma"], "slots": ordenar(t["slots"])})
            horas = (cargas or {}).get(t["turma"])
            if horas:                                   # turmas com cargas diferentes: vale a menor
                e["horas"] = min(horas, e["horas"] or horas)

    hoje = hoje or datetime.date.today().isoformat()
    return {
        "aluno": aluno,
        "horasAluno": curriculo.get("horas_aluno", 0),
        "geradoEm": hoje,
        "curriculo": curriculo["curriculo"],
        "materias": [{k: m[k] for k in ("id", "codigo", "nome", "curto", "sigla", "cor", "horas", "periodo")} for m in materias],
        "turmas": turmas,
        "optativas": [eletivas[n] for n in sorted(eletivas)],
        "optativasHoras": {"total": total, "feitas": min(total, feitas), "porVaga": por_vaga},
        "perfil": perfil,
        "optativasPendentes": [{"nome": d["nome"], "horas": d["horas"]} for d in extras],
        "cursadas": sorted(cursadas, key=lambda c: c["sem"], reverse=True),
        "avisos": [f"{titulo(t['nome'])}, turma {t['turma']}: o SGA mostra um horário que o app não conhece ({t['ilegivel']})"
                   for t in turmas_sga if t.get("ilegivel")],
        "limiteHoras": ajustes.get("limite_horas") or limite or LIMITE_PADRAO,
        "horasComplementares": {"exigidas": curriculo["acg_exigidas"], "feitas": curriculo["acg_feitas"]},
        "horasCurso": curriculo["horas_curso"],
        "datas": datas.montar(calendario, matricula, hoje, ajustes["semanas_letivas"]),
    }
