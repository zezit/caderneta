import copy, json, pathlib
import pytest
from puc.integracoes import materiais
from puc.sync import ErroColeta

AMOSTRA = json.loads((pathlib.Path(__file__).parent / "amostras/materiais.json").read_text(encoding="utf-8"))

@pytest.fixture(scope="module")
def cursos():
    return {c["id"]: c for c in materiais.montar(AMOSTRA)["cursos"]}

def test_cursos_do_mais_novo_ao_sem_semestre():
    r = materiais.montar(AMOSTRA)
    assert [(c["id"], c["semestre"]) for c in r["cursos"]] == [(11, "2026/2"), (12, "2026/2"), (14, "2026/1"), (13, "")]
    assert r["cursos"][3]["nome"] == "Espaço sem nome"

def test_modulos_na_ordem_do_professor_com_alvo(cursos):
    m = cursos[11]["modulos"]
    assert [x["nome"] for x in m] == ["Unidade 1: Limites", "Unidade 2: Derivadas", "Unidade 3"]
    assert [(i["tipo"], i["titulo"], i["alvo"]) for i in m[0]["itens"]] == [
        ("titulo", "Leituras", None), ("pagina", "Boas-vindas", "boas-vindas"), ("arquivo", "Apostila de limites.pdf", 901),
        ("teste", "Sem título", "https://pucminas.instructure.com/courses/11/modules/items/4")]
    assert m[1]["itens"][0]["alvo"] == "https://videos.example/v?id=9" and [i["bloqueado"] for i in m[1]["itens"]] == [False, True, True]
    assert (m[1]["fechado"], m[2]["fechado"], m[2]["itens"]) == (False, True, [])

def test_pagina_renomeada_e_pagina_fechada(cursos):
    itens = cursos[12]["modulos"][0]["itens"]
    assert itens[0]["alvo"] == "roteiro" and [p["id"] for p in cursos[12]["paginas"]] == ["roteiro", "fechada"]
    assert cursos[12]["paginas"][1] == {"id": "fechada", "titulo": "Fechada", "quando": None, "html": None, "texto": "", "falta": "fechada"}

def test_paginas_da_mais_nova_para_a_mais_antiga(cursos):
    p = cursos[11]["paginas"]
    assert [(x["id"], x["quando"], x["falta"]) for x in p] == [("formulas", "2026-09-09T22:30", ""), ("boas-vindas", "2026-08-03T09:00", ""), ("reservada", None, "fechada")]
    assert p[0]["texto"] == "Derivada de x² é 2x ." and "<script" not in p[0]["html"]
    assert cursos[14]["paginas"][0]["falta"] == "limite"

def test_html_sem_endereco_assinado(cursos):
    html = next(p["html"] for p in cursos[11]["paginas"] if p["id"] == "boas-vindas")
    assert 'href="https://pucminas.instructure.com/files/904"' in html and 'href="https://pucminas.instructure.com/courses/11/pages/formulas"' in html
    assert "<img" not in html and "Imagem: capa da apostila" in html
    assert "<iframe" not in html and '<a href="https://videos.example/embed/9">Conteúdo incorporado: Aula 1</a>' in html
    tudo = json.dumps(materiais.montar(AMOSTRA))
    assert "verifier" not in tudo and "segredo" not in tudo

@pytest.mark.parametrize("sujo, limpo", [
    ("https://pucminas.instructure.com/files/9/download?download_frd=1&verifier=a", "https://pucminas.instructure.com/files/9"),
    ("https://inst-fs-gru-prod.inscloudgate.net/files/abc-1/a.pdf?token=ey.J", "https://inst-fs-gru-prod.inscloudgate.net/files/abc-1/a.pdf"),
    ("https://x.example/a?X-Amz-Signature=1&b=2", "https://x.example/a?b=2"), ("https://x.example/a?access_token=1&amp;c=3#p", "https://x.example/a?c=3#p"),
    ("https://x.example/busca?q=limite&pag=2", "https://x.example/busca?q=limite&pag=2"),
    ("https://x.example/files/10/slides", "https://x.example/files/10/slides"), (None, None)])
def test_endereco_limpo(sujo, limpo):
    assert materiais.endereco(sujo) == limpo
    assert materiais.endereco(limpo) == limpo

def test_arquivos_sem_repetir_com_origem(cursos):
    a = {x["id"]: x for x in cursos[11]["arquivos"]}
    assert list(a) == [903, 902, 901, 904, 905] and len(cursos[11]["arquivos"]) == 5
    assert a[901] == {"id": 901, "nome": "Apostila de limites.pdf", "tamanho": 2411724, "tipo": "PDF", "pasta": "Aulas/Unidade 1",
                      "quando": "2026-08-01T07:00", "origem": "arquivos", "bloqueado": False}
    assert (a[902]["pasta"], a[902]["tamanho"]) == ("", 0)                # raiz e arquivo vazio não são "ausente"
    assert (a[904]["origem"], a[904]["pasta"], a[904]["tipo"]) == ("pagina", None, "Word")
    assert (a[905]["nome"], a[905]["origem"], a[905]["bloqueado"], a[905]["tamanho"]) == ("Gabarito reservado.pdf", "modulo", True, None)
    assert [(x["id"], x["origem"]) for x in cursos[12]["arquivos"]] == [(952, "pagina"), (951, "modulo")]
    assert cursos[12]["sem_acesso"] == 1 and cursos[11]["sem_acesso"] == 0

def test_abas_fechadas(cursos):
    assert {i: c["fechado"] for i, c in cursos.items()} == {11: [], 12: ["Páginas", "Arquivos"], 14: ["Módulos", "Arquivos"], 13: []}

def test_paginas_cortadas_sao_contadas():
    assert materiais.montar(AMOSTRA)["paginas_sem_texto"] == 1

# ---------- coleta ----------
class CanvasFalso:
    def __init__(self, rotas, cursos): self.rotas, self._cursos, self.pedidos = rotas, cursos, []
    def cursos(self): return self._cursos
    def lote(self, caminhos):
        caminhos = list(dict.fromkeys(caminhos))
        self.pedidos.append(caminhos)
        return {c: copy.deepcopy(self.rotas.get(c.split("?")[0])) for c in caminhos}

def curso(i, nome="Curso - 2026/2"): return {"id": i, "name": nome, "course_code": "C", "term": {"name": "2026/2"}, "teachers": [{"display_name": "x"}], "calendar": {"ics": "segredo"}}

def test_coleta_segue_modulos_e_paginas_quando_as_abas_estao_fechadas():
    item = {"id": 1, "position": 1, "title": "t", "html_url": "h", "content_details": {"locked_for_user": False}, "module_id": 5}
    rotas = {"/courses/1/modules": [{"id": 5, "position": 1, "name": "M", "state": "x", "items": [{**item, "type": "Page", "page_url": "aula-1"}]}, {"id": 6, "position": 2, "name": "Grande"}],
             "/courses/1/modules/6/items": [{**item, "type": "File", "content_id": 70, "url": "u?verifier=segredo"}],
             "/courses/1/pages/aula-1": {"url": "aula-1", "title": "Aula", "updated_at": None, "body": '<a href="https://pucminas.instructure.com/courses/1/files/71/download?verifier=segredo">x</a>', "last_edited_by": {"display_name": "Alguém"}},
             "/files/70": {"id": 70, "display_name": "a.pdf", "size": 3, "url": "https://x/?verifier=segredo", "uuid": "segredo"},
             "/files/71": {"id": 71, "display_name": "b.pdf", "size": 4, "url": "https://x/?verifier=segredo"}}
    c = CanvasFalso(rotas, [curso(1)])
    bruto = materiais.coletar(c)
    texto = json.dumps(bruto)
    assert "segredo" not in texto and "verifier" not in texto and "Alguém" not in texto and "teachers" not in texto
    r = materiais.montar(bruto)["cursos"][0]
    assert [(a["id"], a["origem"]) for a in r["arquivos"]] == [(70, "modulo"), (71, "pagina")] and r["fechado"] == ["Páginas", "Arquivos"]
    assert [i["alvo"] for m in r["modulos"] for i in m["itens"]] == ["aula-1", 70]
    assert len(c.pedidos) == 4

def test_coleta_nao_busca_de_novo_o_que_a_aba_arquivos_ja_trouxe():
    rotas = {"/courses/1/modules": [{"id": 5, "position": 1, "name": "M", "items": [{"id": 1, "position": 1, "type": "File", "title": "t", "content_id": 70}]}],
             "/courses/1/pages": [], "/courses/1/folders": [], "/courses/1/files": [{"id": 70, "display_name": "a.pdf", "size": 3}]}
    c = CanvasFalso(rotas, [curso(1)])
    materiais.coletar(c)
    assert not [p for l in c.pedidos for p in l if p.startswith("/files/")]

def test_corte_de_paginas_e_dividido_entre_os_cursos_e_repetivel():
    rotas = {f"/courses/{i}/pages": [{"url": f"p{n:03}", "title": "t", "updated_at": f"2026-01-{n % 28 + 1:02}T00:00:00Z", "locked_for_user": False} for n in range(qtd)] for i, qtd in ((1, 400), (2, 10))}
    pedidas = []
    for ordem in ([curso(1), curso(2)], [curso(2), curso(1)]):
        c = CanvasFalso(rotas, ordem)
        r = materiais.montar(materiais.coletar(c))
        pedidas.append(sorted(p for l in c.pedidos for p in l if "/pages/" in p))
        assert r["paginas_sem_texto"] == 110
    assert pedidas[0] == pedidas[1] and len(pedidas[0]) == 300 and sum("/courses/2/" in p for p in pedidas[0]) == 10

def test_sem_curso_ativo():
    assert materiais.montar(materiais.coletar(CanvasFalso({}, []))) == {"cursos": [], "paginas_sem_texto": 0}

def test_formato_inesperado_e_erro():
    with pytest.raises((ErroColeta, ValueError, KeyError, TypeError)):
        materiais.coletar(CanvasFalso({"/courses/1/modules": [{"id": 1}], "/courses/1/files": [{"display_name": "sem id"}]}, [curso(1)]))
