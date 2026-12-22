"""Tarefas, testes, fóruns e eventos com prazo, de todas as fontes do Canvas, numa lista só."""
import datetime
from urllib.parse import urljoin
from ..collect.canvas import HOST
from ..texto import curso, data_local

SISTEMA, TITULO, ORIGEM = "canvas", "Hoje", "Canvas, planejador e tarefas dos cursos"
LISTA = "itens"

_TIPOS = {"assignment": "tarefa", "quiz": "teste", "discussion_topic": "forum", "calendar_event": "evento", "planner_note": "anotacao", "wiki_page": "pagina"}
_SEM_ENTREGA = {"none", "on_paper", "not_graded", "wiki_page"}
_ENVIO = ("workflow_state", "submitted_at", "excused", "redo_request", "missing")
_TAREFA = ("id", "name", "course_id", "due_at", "lock_at", "points_possible", "submission_types", "html_url", "quiz_id")
_PLANO = ("plannable_type", "plannable_id", "course_id", "context_name", "plannable_date", "html_url")

def _so(d, campos) -> dict:
    return {c: (d or {}).get(c) for c in campos}

def _tarefa(a) -> dict:
    return {**_so(a, _TAREFA), "topico": (a.get("discussion_topic") or {}).get("id")}

def coletar(canvas):
    cursos = canvas.cursos()
    # quem é só monitor ou professor de um espaço não tem tarefa própria nele: de lá ficam só os eventos
    aluno = [c for c in cursos if any(m.get("type") == "student" for m in c.get("enrollments") or [])]
    alheios = {c["id"] for c in cursos} - {c["id"] for c in aluno}
    inicio = datetime.date.today() - datetime.timedelta(days=30)
    planner = f"/planner/items?start_date={inicio}&per_page=100"
    atrasadas = "/users/self/missing_submissions?include[]=course&per_page=100"
    tarefas = {str(c["id"]): f"/courses/{c['id']}/assignments?include[]=submission&per_page=100" for c in aluno}
    r = canvas.lote([planner, atrasadas, *tarefas.values()])

    def lista(caminho, enxugar):
        return None if r[caminho] is None else [
            enxugar(x) for x in r[caminho] if x.get("course_id") not in alheios or x.get("plannable_type") in ("calendar_event", "planner_note")]
    return {
        "cursos": [{**_so(c, ("id", "name", "course_code")), "term": _so(c.get("term"), ("name",))} for c in cursos],
        "planner": lista(planner, lambda p: {
            **_so(p, _PLANO), "plannable": _so(p.get("plannable"), ("title", "points_possible", "assignment_id", "lock_at")),
            "submissions": _so(p["submissions"], ("submitted", "graded", "excused", "missing", "redo_request")) if p.get("submissions") else None}),
        "atrasadas": lista(atrasadas, lambda a: {**_tarefa(a), "course": _so(a.get("course"), ("id", "name", "course_code"))}),
        "tarefas": {n: lista(caminho, lambda a: {**_tarefa(a), "submission": _so(a.get("submission"), _ENVIO)}) for n, caminho in tarefas.items()}}

def _exige(tipos):
    """True ou False quando o Canvas diz; None quando a entrega é fora dele ou o tipo não veio."""
    if not tipos or "external_tool" in tipos:
        return None
    return not set(tipos) <= _SEM_ENTREGA

def _situacao(exige, dispensada, refazer, corrigida, entregue, faltou) -> str:
    if dispensada:
        return "sem_entrega"
    if corrigida and not refazer:                      # zero automático não é correção; presencial com nota não vem como faltante
        return "nao_entregue" if faltou and exige and not entregue else "corrigida"
    if entregue and not refazer:
        return "entregue"
    return "sem_entrega" if exige is False else "pendente"

def _item(chave, tipo, titulo, do_curso, quando, fecha, pontos, url, exige, envio) -> dict:
    dispensada, refazer = bool(envio.get("excused")), bool(envio.get("redo_request"))
    if exige is None and envio.get("missing"):
        exige = True
    return {"id": "-".join(map(str, chave)), "tipo": tipo, "titulo": " ".join((titulo or "").split()),
            "curso": do_curso["nome"] if do_curso else None, "semestre": do_curso["semestre"] if do_curso else "",
            "quando": data_local(quando), "fecha": data_local(fecha), "pontos": pontos,
            "situacao": _situacao(exige, dispensada, refazer, envio.get("graded"), envio.get("submitted"), envio.get("missing")),
            "exige": exige, "dispensada": dispensada, "refazer": refazer,
            "entregue_em": data_local(envio.get("submitted_at")), "url": urljoin(HOST, url) if url else ""}

def _da_tarefa(a, do_curso, envio) -> dict:
    tipos = a["submission_types"] or []
    tipo = "teste" if a["quiz_id"] or "online_quiz" in tipos else "forum" if "discussion_topic" in tipos else "tarefa"
    estado = envio.get("workflow_state")
    envio = {**envio, "graded": estado == "graded", "submitted": bool(envio.get("submitted_at")) or estado in ("submitted", "pending_review")}
    return _item(("assignment", a["id"]), tipo, a["name"], do_curso, a["due_at"], a["lock_at"], a["points_possible"], a["html_url"], _exige(tipos), envio)

def montar(bruto):
    """A lista de tarefas do curso manda; atrasadas e planejador só acrescentam o que falta nela."""
    cursos = {c["id"]: curso(c) for c in bruto["cursos"]}
    itens, apelidos = {}, {}

    def juntar(chave, novo):
        atual = itens.setdefault(chave, novo)
        if atual["quando"] is None:
            atual["quando"] = novo["quando"]
        if atual["exige"] is None:
            atual["exige"] = novo["exige"]
        if atual["situacao"] == "pendente" and novo["situacao"] == "nao_entregue":
            atual["situacao"] = "nao_entregue"

    def tarefa(a, do_curso, envio):
        chave = ("assignment", a["id"])
        apelidos.update({(tipo, a[campo]): chave for tipo, campo in (("quiz", "quiz_id"), ("discussion_topic", "topico")) if a[campo]})
        juntar(chave, _da_tarefa(a, do_curso, envio))

    for n, lista in bruto["tarefas"].items():
        for a in lista or []:
            tarefa(a, cursos[int(n)], a["submission"])
    for a in bruto["atrasadas"] or []:
        tarefa(a, cursos.get(a["course_id"]) or curso({**a["course"], "id": a["course_id"]}), {"missing": True})
    for p in bruto["planner"] or []:
        tipo, dentro, n = p["plannable_type"], p["plannable"], p["course_id"]
        if tipo == "announcement":                      # avisos têm tela própria
            continue
        chave = (tipo, p["plannable_id"])
        chave = ("assignment", dentro["assignment_id"]) if dentro["assignment_id"] else apelidos.get(chave, chave)
        do_curso = cursos.get(n) or (curso({"id": n, "name": p["context_name"]}) if n else None)
        envio = p["submissions"] or {}
        exige = False if not envio else True if tipo in ("quiz", "discussion_topic") else None
        juntar(chave, _item(chave, _TIPOS.get(tipo, "outro"), dentro["title"], do_curso, p["plannable_date"], dentro["lock_at"],
                            dentro["points_possible"], p["html_url"], exige, envio))

    com_data = [i for i in itens.values() if i["quando"] or i["entregue_em"] or i["situacao"] in ("pendente", "nao_entregue")]
    fechados = [nome for nome, campo in (("planejador do Canvas", "planner"), ("lista de atrasadas do Canvas", "atrasadas")) if bruto[campo] is None]
    return {"itens": sorted(com_data, key=lambda i: (i["quando"] is None, i["quando"] or "", i["id"])),
            "sem_data": len(itens) - len(com_data),
            "fechados": fechados + sorted(cursos[int(n)]["nome"] for n, lista in bruto["tarefas"].items() if lista is None)}

def novidades(resultado) -> dict:
    """Tarefa nova ou prazo mudado. Prova com data, evento e teste sem tarefa sai por Provas, para não aparecer duas vezes."""
    from .provas import eh_prova
    return {i["id"]: {"tipo": "tarefa", "titulo": i["titulo"] or "Sem título", "curso": i["curso"], "detalhe": i["quando"] or "", "tela": "hoje", "item": i["id"]}
            for i in resultado["itens"] if i["tipo"] not in ("evento", "anotacao") and not i["id"].startswith("quiz-") and not (i["quando"] and eh_prova(i["titulo"]))}
