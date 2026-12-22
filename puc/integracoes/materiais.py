"""Módulos, páginas e arquivos de cada curso. O download fica em puc/arquivos.py, a pedido."""
import re
from urllib.parse import quote
from ..collect.canvas import HOST
from ..comum import normalizar
from ..sync import ErroColeta
from ..texto import curso, data_local, endereco, limpar, sem_html

SISTEMA, TITULO, ORIGEM = "canvas", "Materiais", "Canvas, módulos, páginas e arquivos"
LISTA = "cursos"

MAX_PAGINAS = 300
_TIPOS = {"SubHeader": "titulo", "Page": "pagina", "File": "arquivo", "ExternalUrl": "link", "ExternalTool": "ferramenta",
          "Assignment": "tarefa", "Quiz": "teste", "Discussion": "discussao"}
_CLASSES = {"pdf": "PDF", "doc": "Word", "ppt": "Apresentação", "xls": "Planilha", "image": "Imagem", "video": "Vídeo", "audio": "Áudio",
            "zip": "Compactado", "text": "Texto", "html": "Página web", "code": "Código"}

def _citados(corpo) -> list:
    return re.findall(rf"{re.escape(HOST)}/files/(\d+)(?![\d~])", corpo)

# ---------- coleta ----------
def _so(objeto, obrigatorios, outros=()) -> dict:
    if falta := [c for c in obrigatorios if objeto.get(c) is None]:
        raise ErroColeta(f"O Canvas mudou o formato dos materiais: falta {falta[0]}")
    return {c: objeto.get(c) for c in (*obrigatorios, *outros)}

def _item(i):
    return {**_so(i, ("id", "position", "type"), ("title", "page_url", "content_id", "html_url")), "external_url": endereco(i.get("external_url")),
            "locked_for_user": bool((i.get("content_details") or {}).get("locked_for_user"))}

def _arquivo(a):
    return _so(a, ("id", "display_name"), ("folder_id", "mime_class", "size", "updated_at", "locked_for_user"))

def _pagina(p):
    return _so(p, ("url",), ("title", "updated_at", "locked_for_user"))

def _lista(valor, ler):
    return None if valor is None else [ler(v) for v in valor]

def coletar(canvas):
    cursos = sorted(canvas.cursos(), key=lambda c: c["id"])
    abas = {"modulos": "modules?include[]=items&include[]=content_details&per_page=100", "paginas": "pages?per_page=100",
            "arquivos": "files?per_page=100", "pastas": "folders?per_page=100"}
    r = canvas.lote(f"/courses/{c['id']}/{aba}" for c in cursos for aba in abas.values())
    pedacos = [{nome: r[f"/courses/{c['id']}/{aba}"] for nome, aba in abas.items()} for c in cursos]

    # módulo com itens demais vem sem eles
    def itens_de(c, m):
        return f"/courses/{c['id']}/modules/{m['id']}/items?include[]=content_details&per_page=100"
    r = canvas.lote(itens_de(c, m) for c, p in zip(cursos, pedacos) for m in p["modulos"] or [] if m.get("items") is None)
    saida = []
    for c, p in zip(cursos, pedacos):
        modulos = _lista(p["modulos"], lambda m: {**_so(m, ("id", "position", "name")),
                                                  "items": _lista(m["items"] if m.get("items") is not None else r[itens_de(c, m)], _item)})
        saida.append({"curso": {**{k: c.get(k) for k in ("id", "name", "course_code")}, "term": {"name": (c.get("term") or {}).get("name")}},
                      "modulos": modulos, "paginas": _lista(p["paginas"], _pagina), "arquivos": _lista(p["arquivos"], _arquivo),
                      "pastas": None if p["pastas"] is None else {str(f["id"]): f["full_name"] for f in p["pastas"]}})

    # um pouco de cada curso, das páginas mais novas para as mais antigas, até o limite
    fila = []
    for n, c in enumerate(saida):
        abertas = sorted((p for p in c["paginas"] or [] if not p["locked_for_user"]), key=lambda p: p["url"])
        abertas.sort(key=lambda p: p["updated_at"] or "", reverse=True)
        slugs = [p["url"] for p in abertas] + [i["page_url"] for i in _itens(c) if i["type"] == "Page" and i["page_url"]]
        presas = {p["url"] for p in c["paginas"] or [] if p["locked_for_user"]}
        fila += [(vez, n, s) for vez, s in enumerate(s for s in dict.fromkeys(slugs) if s not in presas)]
    pedidas = {(n, s): f"/courses/{saida[n]['curso']['id']}/pages/{quote(s, safe='')}" for _, n, s in sorted(fila)[:MAX_PAGINAS]}
    r = canvas.lote(pedidas.values())
    for n, c in enumerate(saida):
        c["corpos"] = {s: r[p] and {**_pagina(r[p]), "body": limpar(r[p].get("body"))} for (k, s), p in pedidas.items() if k == n}

    def faltantes(c):
        tem = {a["id"] for a in c["arquivos"] or []}
        ids = {i["content_id"] for i in _itens(c) if i["type"] == "File" and i["content_id"]}
        ids |= {int(i) for p in c["corpos"].values() if p for i in _citados(p["body"])}
        return sorted(ids - tem)
    r = canvas.lote(f"/files/{i}" for c in saida for i in faltantes(c))
    for c in saida:
        c["citados"] = {str(i): r[f"/files/{i}"] and _arquivo(r[f"/files/{i}"]) for i in faltantes(c)}
    return {"cursos": saida}

def _itens(c) -> list:
    return [i for m in c["modulos"] or [] for i in m["items"] or []]

# ---------- montagem ----------
def _por_data(lista):
    """Do mais novo ao mais antigo; sem data no fim; empate pelo id."""
    return sorted(sorted(lista, key=lambda x: x["id"]), key=lambda x: x["quando"] or "", reverse=True)

def _tipo(a):
    final = re.search(r"\.([A-Za-z0-9]{1,8})$", a["display_name"])
    return _CLASSES.get(a["mime_class"]) or (final[1].upper() if final else "Outro")

def _montar_arquivos(c):
    pastas = {int(i): n.partition("/")[2] for i, n in (c["pastas"] or {}).items()}       # sem o "course files" da frente
    titulos = {i["content_id"]: i["title"] for i in reversed(_itens(c)) if i["type"] == "File" and i["content_id"]}
    def ler(a, origem):
        return {"id": a["id"], "nome": a["display_name"], "tamanho": a["size"], "tipo": _tipo(a), "pasta": pastas.get(a["folder_id"]),
                "quando": data_local(a["updated_at"]), "origem": origem, "bloqueado": bool(a["locked_for_user"])}
    achados = {a["id"]: ler(a, "arquivos") for a in c["arquivos"] or []}
    sem_acesso = 0
    for id, a in sorted((int(i), a) for i, a in c["citados"].items()):
        if a:
            achados.setdefault(id, ler(a, "modulo" if id in titulos else "pagina"))
        elif id in titulos:
            nome = titulos[id] or f"Arquivo {id}"
            achados.setdefault(id, {"id": id, "nome": nome, "tamanho": None, "tipo": _tipo({"mime_class": None, "display_name": nome}), "pasta": None,
                                    "quando": None, "origem": "modulo", "bloqueado": True})
        else:
            sem_acesso += 1
    return _por_data(achados.values()), sem_acesso

def _montar_paginas(c):
    """Também devolve o endereço atual de cada página: a que mudou de nome atende pelos dois."""
    atual = {s: p["url"] for s, p in c["corpos"].items() if p}
    base = {p["url"]: p for p in c["paginas"] or []}
    for i in _itens(c):
        if i["type"] == "Page" and i["page_url"] and atual.get(i["page_url"], i["page_url"]) not in base:
            url = atual.get(i["page_url"], i["page_url"])
            base[url] = {**(c["corpos"].get(i["page_url"]) or {"title": i["title"], "updated_at": None, "locked_for_user": False}), "url": url}
    corpos = {atual.get(s, s): p for s, p in c["corpos"].items()}
    paginas = []
    for url, p in base.items():
        corpo = corpos.get(url)
        presa = p["locked_for_user"] or (url in corpos and (not corpo or corpo["locked_for_user"]))
        falta = "fechada" if presa else "" if corpo else "limite"
        html = None if falta else limpar(corpo["body"])
        paginas.append({"id": url, "titulo": p["title"] or url, "quando": data_local(p["updated_at"]), "html": html, "texto": sem_html(html), "falta": falta})
    return _por_data(paginas), atual

def _montar_item(i, atual):
    tipo = _TIPOS.get(i["type"], "outro")
    alvo = {"titulo": None, "pagina": atual.get(i["page_url"], i["page_url"]), "arquivo": i["content_id"], "link": endereco(i["external_url"])}.get(tipo, i["html_url"])
    return {"tipo": tipo, "titulo": i["title"] or "Sem título", "alvo": alvo, "bloqueado": i["locked_for_user"]}

def montar(bruto):
    cursos = []
    for c in bruto["cursos"]:
        paginas, atual = _montar_paginas(c)
        arquivos, sem_acesso = _montar_arquivos(c)
        ordem = lambda x: (x["position"], x["id"])
        modulos = [{"nome": m["name"], "fechado": m["items"] is None, "itens": [_montar_item(i, atual) for i in sorted(m["items"] or [], key=ordem)]}
                   for m in sorted(c["modulos"] or [], key=ordem)]
        dados = curso(c["curso"])
        cursos.append({"id": dados["id"], "nome": dados["nome"], "semestre": dados["semestre"], "modulos": modulos, "paginas": paginas, "arquivos": arquivos,
                       "sem_acesso": sem_acesso, "fechado": [n for k, n in (("modulos", "Módulos"), ("paginas", "Páginas"), ("arquivos", "Arquivos")) if c[k] is None]})
    cursos.sort(key=lambda c: (normalizar(c["nome"]), c["id"]))
    cursos.sort(key=lambda c: c["semestre"], reverse=True)
    return {"cursos": cursos, "paginas_sem_texto": sum(p["falta"] == "limite" for c in cursos for p in c["paginas"])}

def novidades(resultado) -> dict:
    """Arquivo, página e link que abrem. O que está fechado só conta quando abrir; tarefa e teste dos módulos saem em Hoje."""
    r = {}
    for c in resultado["cursos"]:
        def nova(chave, tipo, titulo, detalhe, **item):
            r.setdefault(chave, {"tipo": tipo, "titulo": titulo, "curso": c["nome"], "detalhe": detalhe, "tela": "materiais", "item": {"curso": c["id"], **item}})
        for a in c["arquivos"]:
            if not a["bloqueado"]:
                nova(f"arquivo-{a['id']}", "arquivo", a["nome"], "", arquivo=a["id"], nome=a["nome"])
        for p in c["paginas"]:
            if p["falta"] != "fechada":
                nova(f"pagina-{c['id']}-{p['id']}", "pagina", p["titulo"], p["quando"] or "", pagina=p["id"])
        for i in (i for m in c["modulos"] for i in m["itens"]):
            if i["tipo"] in ("link", "ferramenta") and not i["bloqueado"]:
                nova(f"link-{c['id']}-{i['alvo'] or i['titulo']}", "link", i["titulo"], "", modulo=i["titulo"])
    return r
