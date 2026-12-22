"""Avisos dos cursos, mensagens da caixa de entrada e fóruns, em uma lista só. Nada aqui marca item como lido no Canvas.

Cada item: id, tipo (aviso, mensagem ou forum), titulo, de, curso, quando, naoLido, texto, partes [{autor, quando, texto, nivel, anexos}],
anexos (os do próprio aviso ou fórum), respostas (quantas o Canvas diz ter) e url.
Avisos e fóruns têm html e pendente (o Canvas ainda não tinha as respostas prontas); mensagens têm pessoas.
"""
import datetime
from ..collect.canvas import HOST
from ..texto import curso, data_local, endereco, limpar, limpar_texto, sem_html

SISTEMA, TITULO, ORIGEM = "canvas", "Avisos e mensagens", "Canvas, avisos, caixa de entrada e fóruns"
LISTA = "itens"
MAX_CONVERSAS, MAX_RESPOSTAS = 60, 40
MONTANDO = 503      # o Canvas ainda não tem pronta a árvore de respostas deste tópico
_TOPICO = ("id", "title", "posted_at", "created_at", "last_reply_at", "read_state", "unread_count", "discussion_subentry_count", "html_url", "message")
_CONVERSA = ("id", "subject", "workflow_state", "last_message", "last_message_at", "context_name", "context_code", "audience")

def _so(objeto, campos) -> dict:
    return {c: objeto.get(c) for c in campos}

def _arquivos(objeto) -> list:
    achados = objeto.get("attachments") or [a for a in (objeto.get("attachment"), objeto.get("media_comment")) if a]
    if objeto.get("attachments") and objeto.get("media_comment"):
        achados = [*achados, objeto["media_comment"]]
    return [{"display_name": a.get("display_name"), "url": endereco(a.get("url"))} for a in achados]

def _topico(t) -> dict:
    return {**_so(t, _TOPICO), "message": limpar(t.get("message")), "autor": (t.get("author") or {}).get("display_name") or t.get("user_name"), "attachments": _arquivos(t)}

def _mensagem(m) -> dict:
    return {**_so(m, ("id", "author_id", "created_at")), "body": limpar_texto(m.get("body")), "attachments": _arquivos(m),
            "forwarded_messages": [_mensagem(e) for e in m.get("forwarded_messages") or []]}

def _respostas(visao, eu=frozenset()) -> list | None:
    """Todas as respostas em uma lista só. As de new_entries ainda não entraram na árvore pronta do Canvas ou corrigem uma dela."""
    if visao is None:
        return None
    nomes = {p.get("id"): p.get("display_name") for p in visao.get("participants") or []}
    achadas, fila = {}, [*(visao.get("view") or []), *(visao.get("new_entries") or [])]
    while fila:
        r = fila.pop(0)
        fila[:0] = r.get("replies") or []
        achadas[r["id"]] = {**_so(r, ("id", "parent_id", "created_at")), "message": limpar(r.get("message")), "autor": nomes.get(r.get("user_id")), "meu": r.get("user_id") in eu,
                            "deleted": bool(r.get("deleted")), "attachments": _arquivos(r)}
    return list(achadas.values())

def coletar(canvas) -> dict:
    cursos, hoje = canvas.cursos(), datetime.date.today()
    periodo = f"start_date={hoje - datetime.timedelta(365)}&end_date={hoje + datetime.timedelta(365)}"
    avisos = {c["id"]: f"/announcements?context_codes[]=course_{c['id']}&{periodo}&per_page=100" for c in cursos}
    topicos = {c["id"]: f"/courses/{c['id']}/discussion_topics?per_page=100" for c in cursos}
    caixa = "/conversations?per_page=50&auto_mark_as_read=false"
    r = canvas.lote([*avisos.values(), *topicos.values(), caixa])

    def dos_cursos(caminhos, avisos):
        return {str(c): None if r[p] is None else [_topico(t) for t in r[p] if avisos or not t.get("is_announcement")] for c, p in caminhos.items()}
    avisos, topicos = dos_cursos(avisos, True), dos_cursos(topicos, False)

    com_respostas = {t["id"]: (t["last_reply_at"] or "", t["id"], f"/courses/{c}/discussion_topics/{t['id']}/view?include_new_entries=1")
                     for grupo in (avisos, topicos) for c, lista in grupo.items() for t in lista or [] if t["discussion_subentry_count"]}
    visoes = {id: p for _, id, p in sorted(com_respostas.values(), reverse=True)[:MAX_RESPOSTAS]}
    recentes = sorted(r[caixa] or [], key=lambda c: (c.get("last_message_at") or "", c["id"]), reverse=True)[:MAX_CONVERSAS]
    conversas = {c["id"]: f"/conversations/{c['id']}?auto_mark_as_read=false" for c in recentes}
    eu = {m["user_id"] for c in cursos for m in c.get("enrollments") or [] if m.get("user_id")}      # as matrículas da própria pessoa
    d = canvas.lote(conversas.values())
    arvores = canvas.lote(visoes.values(), tolerar=(MONTANDO,))

    def conversa(c):
        aberta = d[conversas[c["id"]]]
        pessoas = (aberta or c).get("participants") or []
        return {**_so(c, _CONVERSA), "last_message": limpar_texto(c.get("last_message")), "participants": [_so(p, ("id", "name")) for p in pessoas],
                "messages": None if aberta is None else [_mensagem(m) for m in aberta.get("messages") or []]}
    return {"cursos": [{**_so(c, ("id", "name", "course_code")), "term": {"name": (c.get("term") or {}).get("name")}} for c in cursos],
            "avisos": avisos, "topicos": topicos, "respostas": {str(id): _respostas(arvores[p], eu) for id, p in visoes.items() if p in arvores},
            "pendentes": sorted(id for id, p in visoes.items() if p not in arvores),
            "conversas": {"total": None if r[caixa] is None else len(r[caixa]), "itens": [conversa(c) for c in recentes]}}

def _linha(texto) -> str:
    return " ".join((texto or "").split())

def _anexos(objeto) -> list:
    return [{"nome": _linha(a["display_name"]) or "Arquivo sem nome", "url": endereco(a["url"])} for a in objeto["attachments"]]

def _arvore(respostas) -> list:
    """Cada resposta logo abaixo da que ela responde, da mais antiga para a mais nova. Sem a de cima, fica no primeiro nível."""
    ids, filhas = {r["id"] for r in respostas}, {}
    for r in sorted(respostas, key=lambda r: (r["created_at"] or "", r["id"]), reverse=True):
        filhas.setdefault(r["parent_id"] if r["parent_id"] in ids else None, []).append(r)
    pilha, partes = [(r, 0) for r in filhas.get(None, [])], []
    while pilha:
        r, nivel = pilha.pop()
        partes.append({"autor": r["autor"], "quando": data_local(r["created_at"]), "nivel": nivel, "anexos": _anexos(r), "meu": r.get("meu", False),
                       "texto": "Resposta apagada" if r["deleted"] else sem_html(limpar(r["message"]))})
        pilha += [(f, nivel + 1) for f in filhas.get(r["id"], [])]
    return partes

def _do_curso(tipo, t, nome, respostas, pendente) -> tuple:
    html = limpar(t["message"])
    publicado, n = t["posted_at"] or t["created_at"], t["discussion_subentry_count"] or 0
    quando = (t["last_reply_at"] if tipo == "forum" and n else None) or publicado
    return quando, t["id"], {
        "id": f"{tipo}-{t['id']}", "tipo": tipo, "titulo": _linha(t["title"]) or "(sem título)", "de": t["autor"], "curso": nome,
        "quando": data_local(quando), "naoLido": t["read_state"] == "unread" or bool(t["unread_count"]), "texto": sem_html(html),
        "html": html, "partes": _arvore(respostas or []), "respostas": n, "pendente": pendente, "anexos": _anexos(t), "url": t["html_url"]}

def _corpo(m) -> str:
    return "\n\n".join([limpar_texto(m["body"]).strip(), *(f"Mensagem encaminhada:\n{_corpo(e)}" for e in m["forwarded_messages"])]).strip()

def _anexos_da_mensagem(m) -> list:
    return [*_anexos(m), *(a for e in m["forwarded_messages"] for a in _anexos_da_mensagem(e))]

def _da_caixa(c, cursos) -> tuple:
    nomes = {p["id"]: p["name"] for p in c["participants"]}
    pessoas = [nomes[i] for i in c["audience"] or [] if nomes.get(i)]
    codigo, contexto = c["context_code"] or "", _linha(c["context_name"])
    nome = cursos.get(codigo.removeprefix("course_")) or (curso({"id": 0, "name": contexto})["nome"] if contexto and codigo.startswith("course_") else contexto)
    partes = [{"autor": nomes.get(m["author_id"]), "quando": data_local(m["created_at"]), "nivel": 0, "texto": _corpo(m), "anexos": _anexos_da_mensagem(m)}
              for m in sorted(c["messages"] or [], key=lambda m: (m["created_at"] or "", m["id"]))]
    return c["last_message_at"], c["id"], {
        "id": f"mensagem-{c['id']}", "tipo": "mensagem", "titulo": _linha(c["subject"]) or "(sem assunto)",
        "de": (", ".join(pessoas) if len(pessoas) < 4 else f"{pessoas[0]}, {pessoas[1]} e mais {len(pessoas) - 2}") or None,
        "pessoas": pessoas, "curso": nome or None, "quando": data_local(c["last_message_at"]), "naoLido": c["workflow_state"] == "unread",
        "texto": partes[-1]["texto"] if partes else limpar_texto(c["last_message"]), "partes": partes, "respostas": 0, "anexos": [],
        "url": f"{HOST}/conversations/{c['id']}"}

def montar(bruto) -> dict:
    cursos = {str(c["id"]): curso(c)["nome"] for c in bruto["cursos"]}
    respostas, pendentes, caixa = bruto["respostas"], bruto.get("pendentes", []), bruto["conversas"]
    itens = [_do_curso(tipo, t, cursos[c], respostas.get(str(t["id"])), t["id"] in pendentes)
             for tipo, grupo in (("aviso", bruto["avisos"]), ("forum", bruto["topicos"])) for c, lista in grupo.items() for t in lista or []]
    itens += [_da_caixa(c, cursos) for c in caixa["itens"]]
    itens.sort(key=lambda i: (i[0] or "", i[1]), reverse=True)
    itens = [i for _, _, i in itens]
    return {"itens": itens, "conversas": {"total": caixa["total"], "lidas": len(caixa["itens"])},
            "respostas": {"total": sum(1 for i in itens if i["respostas"]), "lidas": len(respostas)}, "pendentes": len(pendentes),
            "fechados": {"avisos": sum(l is None for l in bruto["avisos"].values()), "foruns": sum(l is None for l in bruto["topicos"].values()),
                         "mensagens": sum(c["messages"] is None for c in caixa["itens"]), "respostas": sum(l is None for l in respostas.values())}}

def _ultima_dos_outros(i):
    """Quando alguém escreveu pela última vez, sem contar a própria pessoa. Nulo se só ela escreveu."""
    if not i["partes"]:
        return i["quando"]
    if i["tipo"] == "forum":
        return max((p["quando"] or "" for p in i["partes"] if not p["meu"]), default=None)
    return max((p["quando"] or "" for p in i["partes"] if p["autor"] is None or p["autor"] in i["pessoas"]), default=None)

def novidades(resultado) -> dict:
    """Fórum só entra quando tem resposta: o que vale nota já sai em Hoje como tarefa."""
    r = {}
    for i in resultado["itens"]:
        tipo = "resposta" if i["tipo"] == "forum" else i["tipo"]
        detalhe = "" if tipo == "aviso" else _ultima_dos_outros(i) if tipo == "mensagem" or i["respostas"] else None
        if detalhe is not None:
            r[i["id"]] = {"tipo": tipo, "titulo": i["titulo"], "curso": i["curso"], "detalhe": detalhe, "tela": "avisos", "item": i["id"],
                          **({} if tipo == "aviso" else {"avanca": True})}
    return r
