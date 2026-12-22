"""Notas lançadas no Canvas, por atividade. A nota oficial é a do SGA."""
from ..comum import eh_reavaliacao
from ..texto import curso, data_local
SISTEMA, TITULO, ORIGEM = "canvas", "Notas", "Canvas, atividades e notas dos cursos"
LISTA = "cursos"

_CONCEITO = ("pass_fail", "letter_grade", "gpa_scale")
_ENTREGA = ("assignment_id", "user_id", "score", "grade", "excused", "submitted_at", "workflow_state", "late",
            "seconds_late", "missing", "cached_due_date")

def _so(d, campos):
    return {c: d.get(c) for c in campos}

def _entrega(s):
    return s and {**_so(s, _ENTREGA), "submission_comments": [
        {**_so(c, ("id", "author_id", "author_name", "created_at", "comment")),
         "attachments": [_so(a, ("display_name",)) for a in c.get("attachments") or []]}
        for c in s.get("submission_comments") or []]}

def _cada(lista, f):
    return None if lista is None else [f(x) for x in lista]

def coletar(canvas):
    # quem é só monitor ou professor de um espaço não tem nota própria nele
    cursos = [c for c in canvas.cursos() if any(m.get("type") == "student" for m in c.get("enrollments") or [])]
    base = {str(c["id"]): f"/courses/{c['id']}" for c in cursos}
    grupos = {i: f"{b}/assignment_groups?per_page=100" for i, b in base.items()}
    atividades = {i: f"{b}/assignments?include[]=submission&per_page=100" for i, b in base.items()}
    entregas = {i: f"{b}/students/submissions?student_ids[]=self&include[]=submission_comments&per_page=100" for i, b in base.items()}
    r = canvas.lote([*grupos.values(), *atividades.values(), *entregas.values()])
    return {
        "cursos": [{**_so(c, ("id", "name", "course_code", "apply_assignment_group_weights")),
                    "term": {"name": (c.get("term") or {}).get("name")},
                    "teachers": [_so(p, ("display_name",)) for p in c.get("teachers") or []],
                    "enrollments": [_so(m, ("type", "computed_current_score")) for m in c["enrollments"]]} for c in cursos],
        "grupos": {i: _cada(r[p], lambda g: _so(g, ("id", "name", "position", "group_weight", "rules"))) for i, p in grupos.items()},
        "atividades": {i: _cada(r[p], lambda a: {
            **_so(a, ("id", "name", "assignment_group_id", "points_possible", "due_at", "grading_type", "omit_from_final_grade", "html_url")),
            "submission": _entrega(a.get("submission"))}) for i, p in atividades.items()},
        "entregas": {i: _cada(r[p], _entrega) for i, p in entregas.items()}}

def _situacao(a, s):
    if a["grading_type"] == "not_graded":
        return "nao_vale"
    if s.get("excused"):
        return "dispensada"
    if s.get("workflow_state") == "pending_review":       # questionário com resposta aberta: a nota ainda é parcial
        return "em_correcao"
    if s.get("score") is not None or s.get("grade") is not None:
        return "avaliada"
    if s.get("missing"):
        return "nao_entregue"
    return "entregue" if s.get("submitted_at") else "sem_nota"

def _comentario(c, eu):
    return {"autor": c.get("author_name") or "", "meu": eu is not None and c.get("author_id") == eu, "quando": data_local(c.get("created_at")),
            "texto": (c.get("comment") or "").strip(), "anexos": [x["display_name"] for x in c.get("attachments") or []]}

def _atividade(a, s, grupos):
    s = s or {}
    situacao = _situacao(a, s)
    comentarios = sorted(s.get("submission_comments") or [], key=lambda c: (c.get("created_at") or "", c["id"]))
    nome = (a.get("name") or "").strip() or f"Atividade {a['id']}"
    reavaliacao = eh_reavaliacao(nome)
    return {"id": a["id"], "nome": nome, "reavaliacao": reavaliacao,
            "grupo": grupos.get(a.get("assignment_group_id"), "Sem grupo"), "quando": data_local(a.get("due_at") or s.get("cached_due_date")),
            "valor": a.get("points_possible"), "nota": s.get("score") if situacao == "avaliada" else None,
            "parcial": s.get("score") if situacao == "em_correcao" else None,
            "conceito": s.get("grade") if situacao == "avaliada" and a["grading_type"] in _CONCEITO else None,
            "situacao": situacao, "omitida": bool(a.get("omit_from_final_grade")), "conta": situacao not in ("nao_vale", "dispensada") and not a.get("omit_from_final_grade") and not reavaliacao,
            "entregueEm": data_local(s.get("submitted_at")), "atraso": (s.get("seconds_late") or 0) // 60 if s.get("late") else 0,
            "comentarios": [_comentario(c, s.get("user_id")) for c in comentarios], "url": a.get("html_url")}

def _pontos(atividades):
    contam = [a for a in atividades if a["conta"]]
    soma = lambda valores: round(sum(v or 0 for v in valores), 6)
    return {"distribuidos": soma(a["valor"] for a in contam), "obtidos": soma(a["nota"] for a in contam),
            "semNota": soma(a["valor"] for a in contam if a["nota"] is None)}

def _curso(c, grupos, atividades, entregas):
    com_pesos = bool(c.get("apply_assignment_group_weights"))
    grupos = sorted(grupos or [], key=lambda g: (g.get("position") or 0, g["id"]))
    nomes = {g["id"]: g["name"] for g in grupos}
    por_id = {s["assignment_id"]: s for s in entregas or []}
    pares = [(a.get("assignment_group_id"), _atividade(a, por_id.get(a["id"]) or a.get("submission"), nomes)) for a in atividades]
    pares.sort(key=lambda p: (p[1]["quando"] or "9999", p[1]["id"]))
    resumo = [{"nome": g["name"], "peso": (g.get("group_weight") or 0) if com_pesos else None,
               "descarta": sum((g.get("rules") or {}).get(k) or 0 for k in ("drop_lowest", "drop_highest")),
               "pontos": _pontos(a for i, a in pares if i == g["id"])} for g in grupos]
    if soltas := [a for i, a in pares if i not in nomes]:
        resumo.append({"nome": "Sem grupo", "peso": 0 if com_pesos else None, "descarta": 0, "pontos": _pontos(soltas)})
    base = curso(c)
    medias = [m["computed_current_score"] for m in c["enrollments"] if m["type"] == "student" and m["computed_current_score"] is not None]
    return {"id": base["id"], "nome": base["nome"], "semestre": base["semestre"],
            "professores": sorted({p["display_name"] for p in c["teachers"] if p["display_name"]}),
            "media": medias[0] if medias else None, "comPesos": com_pesos, "grupos": resumo, "semComentarios": entregas is None,
            "atividades": [a for _, a in pares], "pontos": _pontos(a for _, a in pares)}

def montar(bruto):
    cursos, sem_atividade, fechados = [], [], []
    for c in bruto["cursos"]:
        i = str(c["id"])
        atividades = bruto["atividades"][i]
        if atividades:
            cursos.append(_curso(c, bruto["grupos"][i], atividades, bruto["entregas"][i]))
        else:
            (fechados if atividades is None else sem_atividade).append(curso(c)["nome"])
    cursos.sort(key=lambda c: (c["nome"], c["id"]))
    cursos.sort(key=lambda c: c["semestre"], reverse=True)
    return {"cursos": cursos, "semAtividade": sorted(sem_atividade), "fechados": sorted(fechados)}

def novidades(resultado) -> dict:
    """Nota lançada ou alterada. A parcial, de teste ainda em correção, não conta."""
    return {f"nota-{a['id']}": {"tipo": "nota", "titulo": a["nome"], "curso": c["nome"], "detalhe": a["conceito"] or f"{a['nota']:g}", "tela": "notas", "item": [c["id"], a["id"]]}
            for c in resultado["cursos"] for a in c["atividades"] if a["conceito"] or a["nota"] is not None}
