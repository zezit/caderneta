"""Provas, testes, entregas e eventos do calendário do Canvas, cada um uma vez só, para o calendário do mês.

Regras fixas:
- PROVA: o título, sem acento e em maiúsculas, tem uma palavra inteira de _PROVA e nenhuma de _NAO_E_PROVA.
  Pesquisa de opinião nunca é prova. O que sobra é "teste" (questionário do Canvas), "entrega" (tarefa) ou "evento".
- PERÍODO: o que abre e fecha em até 6 horas ocupa esse período. O resto é um prazo: `inicio` é o limite, `fim` é nulo e `prazo` é verdadeiro.
- PROVA PRESENCIAL: o Canvas dá um horário só e não diz se é o início ou o fim: vai como está, com `prazo` falso.
- SEM PRAZO: sem `due_at`, vale a data em que fecha (`lock_at`), marcada com `soFecha`.
- 23:59 em atividade que não se entrega pelo Canvas é o horário que ele põe sozinho: vira dia inteiro, sem horário.
- LIGAÇÃO: teste e tarefa se juntam por `quiz_id` ou `assignment_id`; o id do evento é o do teste.
"""
import re
from datetime import datetime, timedelta
from ..comum import normalizar
from ..texto import curso, data_local

SISTEMA, TITULO, ORIGEM = "canvas", "Provas e calendário", "Canvas, testes, tarefas e calendário dos cursos"
LISTA = "eventos"

_PROVA = re.compile(r"\b(PROVAS?|AVALIACAO|AVALIACOES|REAVALIACAO|EXAMES?|TESTE GLOBAL|TESTES GLOBAIS)\b")
_NAO_E_PROVA = re.compile(r"\b(REVISAO|GABARITO|SIMULADO|VISTA|CORRECAO|RESOLUCAO|LISTA|EXERCICIOS?"      # em volta da prova
                          r"|CONCEITO|HEURISTICA|USABILIDADE|DESEMPENHO|PARES|AUTO|INSTITUCIONAL)\b")     # outro sentido
_SEM_ENTREGA = {"none", "on_paper", "not_graded", "wiki_page"}
_PESQUISAS = {"survey", "graded_survey"}
_PERIODO = timedelta(hours=6)
_POR_PEDIDO = 10                                        # o Canvas ignora os códigos de curso depois do décimo

_DATAS = ("due_at", "lock_at", "unlock_at", "points_possible", "allowed_attempts", "html_url")
_TAREFA = ("id", "name", "submission_types", "quiz_id", *_DATAS)
_ENVIO = ("workflow_state", "submitted_at", "excused", "redo_request")
_TESTE = ("id", "title", "quiz_type", "time_limit", "assignment_id", *_DATAS)
_EVENTO = ("id", "title", "start_at", "end_at", "all_day", "all_day_date", "location_name", "context_code", "effective_context_code", "hidden", "html_url")

def _so(d, campos) -> dict:
    return {c: (d or {}).get(c) for c in campos}

def coletar(canvas):
    """Só as listas. Abrir um teste pelo endereço de tentativas poderia iniciá-lo: não é feito."""
    cursos = canvas.cursos()
    tarefas = {str(c["id"]): f"/courses/{c['id']}/assignments?include[]=submission&per_page=100" for c in cursos}
    testes = {str(c["id"]): f"/courses/{c['id']}/quizzes?per_page=100" for c in cursos}
    codigos = [f"&context_codes[]=course_{c['id']}" for c in cursos]
    grupos = [""] + ["".join(codigos[i:i + _POR_PEDIDO]) for i in range(0, len(codigos), _POR_PEDIDO)]      # sem código: o próprio usuário
    eventos = [f"/calendar_events?type=event&all_events=true&per_page=100{g}" for g in grupos]
    r = canvas.lote([*tarefas.values(), *testes.values(), *eventos])

    def lista(caminho, enxugar):
        return None if r[caminho] is None else [enxugar(x) for x in r[caminho]]
    return {
        "cursos": [{**_so(c, ("id", "name", "course_code")), "term": _so(c.get("term"), ("name",))} for c in cursos],
        "tarefas": {n: lista(c, lambda a: {**_so(a, _TAREFA), "submission": _so(a.get("submission"), _ENVIO)}) for n, c in tarefas.items()},
        "testes": {n: lista(c, lambda q: _so(q, _TESTE)) for n, c in testes.items()},
        "eventos": [lista(c, lambda e: _so(e, _EVENTO)) for c in eventos]}

def eh_prova(titulo) -> bool:
    palavras = " ".join(re.findall(r"[A-Z]+", normalizar(titulo or "")))
    return bool(_PROVA.search(palavras)) and not _NAO_E_PROVA.search(palavras)

def _situacao(tipos, envio):
    """None quando o Canvas não diz: teste sem tarefa ligada ou ferramenta externa ainda sem envio."""
    if envio is None:
        return None
    if envio["excused"]:
        return "dispensada"
    if not envio["redo_request"]:
        if envio["workflow_state"] == "graded":
            return "corrigida"
        if envio["submitted_at"] or envio["workflow_state"] in ("submitted", "pending_review"):
            return "entregue"
    if not tipos or "external_tool" in tipos:
        return None
    return "sem_entrega" if set(tipos) <= _SEM_ENTREGA else "pendente"

def _evento(chave, tipo, titulo, do_curso, url, **resto) -> dict:
    return {"id": chave, "tipo": tipo, "titulo": " ".join((titulo or "").split()), "curso": do_curso["nome"] if do_curso else None,
            "semestre": do_curso["semestre"] if do_curso else "", "inicio": None, "fim": None, "diaInteiro": False, "prazo": False, "soFecha": False,
            "abre": None, "local": None, "valor": None, "tempoMin": None, "tentativas": None, "situacao": None, "url": url or "", **resto}

def _da_atividade(chave, a, q, do_curso) -> dict:
    """a: tarefa, q: teste. Um dos dois pode faltar; o da tarefa vale mais."""
    def campo(nome, *fontes):
        return next((f[nome] for f in fontes if f and f[nome] is not None), None)
    tipos = (a and a["submission_types"]) or []
    titulo = (a and a["name"]) or (q and q["title"])
    pesquisa = bool(q) and q["quiz_type"] in _PESQUISAS
    tipo = "entrega" if pesquisa else "prova" if eh_prova(titulo) else "teste" if chave.startswith("teste-") else "entrega"
    prazo, fecha, abre = (data_local(campo(c, a, q)) for c in ("due_at", "lock_at", "unlock_at"))
    inicio, fim, dia, presencial = prazo or fecha, None, False, bool(tipos) and set(tipos) <= _SEM_ENTREGA
    if inicio and abre and timedelta(0) < datetime.fromisoformat(inicio) - datetime.fromisoformat(abre) <= _PERIODO:
        inicio, fim = abre, inicio
    elif inicio and presencial and inicio.endswith("T23:59"):
        inicio, dia = inicio[:10], True
    return _evento(chave, tipo, titulo, do_curso, campo("html_url", a, q), inicio=inicio, fim=fim, diaInteiro=dia,
                   prazo=bool(inicio) and not fim and not dia and not (presencial and tipo == "prova"), soFecha=bool(fecha and not prazo),
                   abre=abre, valor=campo("points_possible", a, q), tempoMin=q and q["time_limit"], tentativas=campo("allowed_attempts", q, a),
                   situacao=_situacao(tipos, a and a["submission"]))

def _do_calendario(e, cursos) -> dict:
    codigo = re.fullmatch(r"course_(\d+)", e["effective_context_code"] or e["context_code"] or "")
    dia = bool(e["all_day"] and e["all_day_date"])
    inicio, fim = data_local(e["start_at"]), data_local(e["end_at"])
    return _evento(f"evento-{e['id']}", "prova" if eh_prova(e["title"]) else "evento", e["title"], cursos.get(int(codigo[1])) if codigo else None, e["html_url"],
                   inicio=e["all_day_date"] if dia else inicio, fim=fim if not dia and inicio and fim and fim > inicio else None, diaInteiro=dia, local=e["location_name"] or None)

def montar(bruto):
    cursos = {c["id"]: curso(c) for c in bruto["cursos"]}
    eventos = {}
    for n, do_curso in ((str(i), c) for i, c in cursos.items()):
        tarefas, testes = bruto["tarefas"][n] or [], bruto["testes"][n] or []
        teste_da_tarefa = {q["assignment_id"]: q["id"] for q in testes if q["assignment_id"]}
        por_teste = {numero: a for a in tarefas if (numero := a["quiz_id"] or teste_da_tarefa.get(a["id"]))}
        ligadas = {a["id"] for a in por_teste.values()}
        pares = {f"tarefa-{a['id']}": (a, None) for a in tarefas if a["id"] not in ligadas}
        pares |= {f"teste-{numero}": (a, None) for numero, a in por_teste.items()}
        pares |= {f"teste-{q['id']}": (por_teste.get(q["id"]), q) for q in testes}
        eventos |= {chave: _da_atividade(chave, a, q, do_curso) for chave, (a, q) in pares.items()}
    for e in (e for lista in bruto["eventos"] for e in lista or [] if not e["hidden"]):
        novo = _do_calendario(e, cursos)
        eventos[novo["id"]] = novo
    sem_data = [e["tipo"] for e in eventos.values() if not e["inicio"]]
    fechados = {campo: sorted(cursos[int(n)]["nome"] for n, lista in bruto[campo].items() if lista is None) for campo in ("tarefas", "testes")}
    return {"eventos": sorted((e for e in eventos.values() if e["inicio"]), key=lambda e: (e["inicio"], e["id"])),
            "semData": {t: sem_data.count(t) for t in ("prova", "teste", "entrega", "evento")},
            "fechados": {**fechados, "eventos": None in bruto["eventos"]}}

def novidades(resultado) -> dict:
    """Prova marcada ou remarcada. A regra é o título: o que não é prova sai em Hoje. Evento e teste sem tarefa só existem por inteiro aqui.
    Evento sem curso é da agenda da própria pessoa: não é novidade para ela."""
    return {e["id"]: {"tipo": e["tipo"] if e["tipo"] in ("prova", "evento") else "tarefa", "titulo": e["titulo"] or "Sem título", "curso": e["curso"],
                      "detalhe": e["inicio"], "tela": "provas", "item": e["id"]}
            for e in resultado["eventos"] if (e["tipo"] == "evento" and e["curso"]) or eh_prova(e["titulo"]) or (e["tipo"] == "teste" and e["situacao"] is None)}
