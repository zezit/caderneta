"""Cursos já concluídos no Canvas: média, atividades, entregas, arquivos e módulos. O download é a pedido, pela tela."""
from ..comum import normalizar
from ..sync import ErroColeta
from ..texto import curso, data_local

SISTEMA, TITULO, ORIGEM = "canvas", "Cursos anteriores", "Canvas, cursos concluídos"
LISTA = "cursos"

_LISTA = "/courses?enrollment_state=completed&include[]=total_scores&include[]=term&per_page=100"
_ABAS = {"atividades": "assignments?include[]=submission&per_page=100", "arquivos": "files?per_page=100", "modulos": "modules?include[]=items&per_page=100"}
_SEM_ENTREGA = {"none", "on_paper", "not_graded", "wiki_page"}
_TIPOS = {"pdf": "PDF", "doc": "Documento", "ppt": "Apresentação", "xls": "Planilha", "image": "Imagem", "video": "Vídeo", "audio": "Áudio",
          "zip": "Compactado", "text": "Texto", "html": "Página web", "code": "Código"}
_FINAIS = {"pdf": "pdf", "doc": "doc", "docx": "doc", "odt": "doc", "ppt": "ppt", "pptx": "ppt", "odp": "ppt", "xls": "xls", "xlsx": "xls", "ods": "xls",
           "csv": "xls", "png": "image", "jpg": "image", "jpeg": "image", "gif": "image", "mp4": "video", "mp3": "audio", "zip": "zip", "rar": "zip",
           "7z": "zip", "txt": "text", "html": "html"}
# trecho do content-type, na ordem em que é procurado
_CONTEUDOS = (("pdf", "pdf"), ("wordprocessing", "doc"), ("msword", "doc"), ("presentation", "ppt"), ("powerpoint", "ppt"), ("spreadsheet", "xls"),
              ("excel", "xls"), ("zip", "zip"), ("image/", "image"), ("video/", "video"), ("audio/", "audio"), ("text/html", "html"), ("text/", "text"))
_ANEXO = ("id", "display_name", "size", "content-type", "created_at", "locked_for_user")

def _so(d, campos) -> dict:
    return {c: (d or {}).get(c) for c in campos}

def _anexos(envio) -> list:
    """O que o aluno entregou: a versão atual e, quando o Canvas as manda junto, as anteriores."""
    versoes = [envio, *(envio.get("submission_history") or [])]
    return list({a["id"]: _so(a, _ANEXO) for v in versoes for a in v.get("attachments") or []}.values())

def _atividade(a) -> dict:
    envio = a.get("submission") or {}
    return {**_so(a, ("id", "name", "due_at", "points_possible", "submission_types")),
            "submission": {**_so(envio, ("score", "excused", "workflow_state", "submitted_at")), "attachments": _anexos(envio)}}

def _arquivo(a) -> dict:
    return _so(a, ("id", "display_name", "size", "mime_class", "created_at", "locked_for_user"))

def _item(i) -> dict:
    return {**_so(i, ("id", "position", "title", "type", "content_id")), "locked_for_user": bool((i.get("content_details") or {}).get("locked_for_user"))}

def _media(c):
    """A média que o Canvas mostra ao aluno, só com o que foi corrigido; sem ela, a final."""
    notas = [m.get(campo) for campo in ("computed_current_score", "computed_final_score") for m in c.get("enrollments") or []]
    return next((n for n in notas if n is not None), None)

def coletar(canvas):
    cursos = canvas.lote([_LISTA])[_LISTA]
    if cursos is None:
        raise ErroColeta("O Canvas não abriu a lista de cursos concluídos")
    abertos = [c["id"] for c in cursos if not c.get("access_restricted_by_date")]
    r = {}
    for aba in _ABAS.values():
        r.update(canvas.lote(f"/courses/{n}/{aba}" for n in abertos))

    def itens_de(n, m):
        return f"/courses/{n}/modules/{m['id']}/items?per_page=100"
    # módulo com itens demais vem sem eles
    r.update(canvas.lote(itens_de(n, m) for n in abertos for m in r[f"/courses/{n}/{_ABAS['modulos']}"] or [] if m.get("items") is None))

    def lista(n, nome, enxugar):
        valor = r.get(f"/courses/{n}/{_ABAS[nome]}")
        return None if valor is None else [enxugar(x) for x in valor]

    def modulo(n, m):
        itens = m["items"] if m.get("items") is not None else r[itens_de(n, m)]
        return {**_so(m, ("id", "position", "name")), "items": None if itens is None else [_item(i) for i in itens]}
    return {"cursos": [{**_so(c, ("id", "name", "course_code")), "term": _so(c.get("term"), ("name",)), "media": _media(c),
                        "atividades": lista(c["id"], "atividades", _atividade), "arquivos": lista(c["id"], "arquivos", _arquivo),
                        "modulos": lista(c["id"], "modulos", lambda m: modulo(c["id"], m))} for c in cursos]}

def _situacao(a) -> str:
    envio, tipos = a["submission"], a["submission_types"]
    if envio["excused"]:
        return "dispensada"
    if envio["workflow_state"] == "graded":
        return "corrigida"
    if envio["submitted_at"] or envio["workflow_state"] in ("submitted", "pending_review"):
        return "entregue"
    return "sem_entrega" if tipos and set(tipos) <= _SEM_ENTREGA else "nao_entregue"

def _entregas(a) -> list:
    itens = []
    for x in a["submission"].get("attachments") or []:
        nome = x["display_name"] or f"Arquivo {x['id']}"
        classe = next((c for trecho, c in _CONTEUDOS if trecho in (x["content-type"] or "").lower()), None)
        itens.append({"id": x["id"], "nome": nome, "tamanho": x["size"], "tipo": _tipo(classe, nome), "quando": data_local(x["created_at"]),
                      "bloqueado": bool(x["locked_for_user"])})
    return sorted(itens, key=lambda e: (e["quando"] is None, e["quando"] or "", e["id"]))

def _atividades(c) -> list:
    itens = [{"id": a["id"], "nome": a["name"] or "Sem título", "quando": data_local(a["due_at"]), "valor": a["points_possible"],
              "nota": a["submission"]["score"], "situacao": _situacao(a), "entregas": _entregas(a)} for a in c["atividades"] or []]
    itens.sort(key=lambda a: (a["quando"] is None, a["quando"] or "", a["id"]))
    vistos = set()
    for a in itens:                          # o mesmo arquivo em duas atividades fica na primeira
        a["entregas"] = [e for e in a["entregas"] if e["id"] not in vistos]
        vistos |= {e["id"] for e in a["entregas"]}
    return itens

def _tipo(classe, nome) -> str:
    return _TIPOS.get(classe) or _TIPOS.get(_FINAIS.get(nome.rpartition(".")[2].lower())) or "Outro"

def _na_ordem(lista) -> list:
    return sorted(lista or [], key=lambda x: (x["position"] or 0, x["id"]))

def _arquivos(c) -> list:
    """Os da aba Arquivos e os que só aparecem nos módulos, caso comum quando o professor esconde a aba."""
    achados = {}
    for a in c["arquivos"] or []:
        nome = a["display_name"] or f"Arquivo {a['id']}"
        achados[a["id"]] = {"id": a["id"], "nome": nome, "tamanho": a["size"], "tipo": _tipo(a["mime_class"], nome),
                            "quando": data_local(a["created_at"]), "bloqueado": bool(a["locked_for_user"])}
    for i in (i for m in _na_ordem(c["modulos"]) for i in _na_ordem(m["items"])):
        if i["type"] == "File" and i["content_id"]:
            nome = i["title"] or f"Arquivo {i['content_id']}"
            achados.setdefault(i["content_id"], {"id": i["content_id"], "nome": nome, "tamanho": None, "tipo": _tipo(None, nome),
                                                 "quando": None, "bloqueado": i["locked_for_user"]})
    return sorted(achados.values(), key=lambda a: (normalizar(a["nome"]), a["id"]))

def _soma(arquivos) -> dict:
    return {"arquivos": len(arquivos), "bytes": sum(a["tamanho"] or 0 for a in arquivos)}

def montar(bruto):
    cursos = []
    for c in bruto["cursos"]:
        dados, atividades = curso(c), _atividades(c)
        entregues = [{**e, "atividade": a["nome"]} for a in atividades for e in a["entregas"]]
        seus = {e["id"] for e in entregues}
        cursos.append({"id": c["id"], "nome": dados["nome"], "semestre": dados["semestre"], "media": c["media"],
                       # atividades fechadas (None) não provam que o espaço não é disciplina
                       "disciplina": c["media"] is not None or c["atividades"] != [],
                       "atividades": atividades, "arquivos": [a for a in _arquivos(c) if a["id"] not in seus],
                       "entregues": entregues, "total_entregues": _soma(entregues),
                       "modulos": [{"nome": m["name"] or "Sem título", "itens": [i["title"] or "Sem título" for i in _na_ordem(m["items"])]} for m in _na_ordem(c["modulos"])],
                       "fechado": [aba for aba in _ABAS if c[aba] is None]})
    cursos.sort(key=lambda c: (normalizar(c["nome"]), c["id"]))
    cursos.sort(key=lambda c: c["semestre"], reverse=True)
    entregues = _soma([e for c in cursos for e in c["entregues"]])
    return {"cursos": cursos, "totais": {"cursos": len(cursos), **_soma([a for c in cursos for a in c["arquivos"]]),
                                         "entregues": entregues["arquivos"], "bytes_entregues": entregues["bytes"]}}
