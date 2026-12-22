"""Avisos, mensagens e fóruns: o que se pede ao Canvas e o que a tela recebe. Tudo inventado."""
import json
import pathlib
import pytest
from puc.integracoes import avisos

BRUTO = json.loads((pathlib.Path(__file__).parent / "amostras/avisos.json").read_text(encoding="utf-8"))

@pytest.fixture
def tela():
    return avisos.montar(json.loads(json.dumps(BRUTO)))

def item(tela, id):
    return next(i for i in tela["itens"] if i["id"] == id)

def test_mais_novo_primeiro_e_sem_data_no_fim(tela):
    assert [i["id"] for i in tela["itens"]] == ["mensagem-301", "aviso-101", "forum-201", "aviso-102", "mensagem-302", "mensagem-303",
                                                "forum-202", "mensagem-304", "aviso-103"]
    assert item(tela, "mensagem-304")["quando"] is None and item(tela, "aviso-103")["quando"] is None

def test_aviso(tela):
    a = item(tela, "aviso-101")
    assert (a["tipo"], a["de"], a["curso"], a["quando"], a["naoLido"]) == ("aviso", "Professora Amostra", "Cálculo Inventado I", "2026-12-20T11:00", True)
    assert a["texto"] == "Prova na quarta na sala 201.\nImagem clique aqui" and "<b>quarta</b>" in a["html"]
    assert a["anexos"][0] == {"nome": "lista-de-exercicios.pdf", "url": "https://pucminas.instructure.com/files/900"}
    assert item(tela, "aviso-102")["quando"] == "2026-11-03T09:30", "resposta não muda a data do aviso"

def test_campos_ausentes_ficam_ausentes(tela):
    a = item(tela, "aviso-103")
    assert a["de"] is None and a["texto"] == "" and a["curso"] == "REDES-EX"
    assert item(tela, "mensagem-303")["titulo"] == "(sem assunto)" and item(tela, "mensagem-303")["curso"] is None

def test_respostas_do_forum_seguem_a_conversa(tela):
    f = item(tela, "forum-201")
    assert [(p["autor"], p["nivel"], p["texto"]) for p in f["partes"]] == [
        ("Beltrano Inventado", 0, "Cai integral na prova?"), ("Professora Amostra", 1, "Sim, até o item 4."),
        (None, 0, "Resposta apagada"), ("Ciclana Fictícia", 1, "Também tenho essa dúvida."),
        ("Ciclana Fictícia", 0, "Alguém tem o gabarito?")]
    assert f["partes"][3]["anexos"][0]["nome"] == "rascunho.jpg"
    assert f["quando"] == "2026-12-18T20:30" and f["naoLido"] and f["respostas"] == 5

def test_conversa_em_ordem_com_nomes(tela):
    c = item(tela, "mensagem-301")
    assert [(p["autor"], p["quando"]) for p in c["partes"]] == [("Beltrano Inventado", "2026-12-20T18:00"), ("Fulana de Tal Exemplo", "2026-12-20T19:05"),
                                                                ("Beltrano Inventado", "2026-12-20T22:10")]
    assert c["de"] == "Beltrano Inventado" and c["naoLido"] and c["curso"] == "Cálculo Inventado I"
    assert c["texto"].startswith("Fechado!") and "<script>" in c["texto"], "o corpo da mensagem é texto puro: fica como veio"
    assert c["partes"][0]["anexos"][0]["nome"] == "divisao.docx" and "html" not in c
    assert c["url"] == "https://pucminas.instructure.com/conversations/301"

def test_conversa_com_muita_gente_e_encaminhada(tela):
    c = item(tela, "mensagem-302")
    assert c["de"] == "Ciclana Fictícia, Deltrano Exemplo e mais 2" and "Feltrano Teste" in c["pessoas"] and c["curso"] == "Turma Antiga"
    assert c["partes"][0]["texto"] == "Segue o recado da secretaria.\n\nMensagem encaminhada:\nBiblioteca fechada na sexta."

def test_o_que_nao_abriu_e_contado(tela):
    assert tela["fechados"] == {"avisos": 1, "foruns": 1, "mensagens": 1, "respostas": 1} and tela["pendentes"] == 0
    assert tela["conversas"] == {"total": 7, "lidas": 4} and tela["respostas"] == {"total": 3, "lidas": 3}
    assert item(tela, "mensagem-303")["texto"] == "Começo da mensagem que não abriu…" and item(tela, "mensagem-303")["partes"] == []

def test_mensagens_fechadas_por_inteiro():
    r = avisos.montar({**BRUTO, "conversas": {"total": None, "itens": []}})
    assert r["conversas"]["total"] is None and not [i for i in r["itens"] if i["tipo"] == "mensagem"]

class CanvasFalso:
    """Responde no formato do Canvas e anota cada caminho pedido."""
    def __init__(self, conversas=3, foruns=2, fechados=(), montando=()):
        self.pedidos, self.fechados, self.montando = [], fechados, montando
        self.nconv, self.nfor = conversas, foruns

    def cursos(self):
        return [{"id": 11, "name": "Curso A", "course_code": "A", "term": {"name": "2026/2", "id": 1}, "uuid": "segredo", "teachers": []},
                {"id": 12, "name": "Curso B", "course_code": "B", "term": None}]

    def lote(self, caminhos, tolerar=()):
        caminhos = list(caminhos)
        self.pedidos += caminhos
        assert not tolerar or (tolerar == (503,) and all("/view?" in c for c in caminhos)), "só a árvore de respostas pode faltar"
        caminhos = [c for c in caminhos if not (tolerar and any(f in c for f in self.montando))]
        return {c: None if any(f in c for f in self.fechados) else self.corpo(c) for c in caminhos}

    def topico(self, id, dia, n):
        return {"id": id, "title": f"T{id}", "author": {"id": 7, "display_name": "Prof", "avatar_image_url": "http://foto"}, "user_name": "Prof",
                "posted_at": f"2026-01-01T00:{dia:02}:00Z", "created_at": "2026-01-01T00:00:00Z", "last_reply_at": f"2026-01-01T00:{dia:02}:00Z",
                "read_state": "read", "unread_count": 0, "discussion_subentry_count": n, "html_url": "https://x", "message": '<p>m <a href="https://pucminas.instructure.com/files/6/download?verifier=segredo">a</a></p>', "attachments": []}

    def corpo(self, c):
        if c.startswith("/announcements"):
            return [self.topico(1, 1, 0)] if "course_11" in c else []
        if "/view" in c:
            assert c.endswith("/view?include_new_entries=1")
            anexo = {"id": 1, "display_name": "a.pdf", "url": "https://pucminas.instructure.com/courses/11/files/5/download?verifier=segredo", "thumbnail_url": "http://foto"}
            return {"participants": [{"id": 7, "display_name": "Ana", "avatar_image_url": "http://foto"}], "unread_entries": [],
                    "view": [{"id": 1, "parent_id": None, "user_id": 7, "created_at": "2026-01-01T00:00:00Z", "message": "<p>velha</p>", "attachment": anexo,
                              "attachments": [anexo], "replies": [{"id": 2, "parent_id": 1, "deleted": True, "created_at": "2026-01-02T00:00:00Z"}]}],
                    "new_entries": [{"id": 1, "parent_id": None, "user_id": 7, "created_at": "2026-01-01T00:00:00Z", "message": "<p>corrigida</p>"},
                                    {"id": 3, "parent_id": 2, "user_id": 8, "created_at": "2026-01-03T00:00:00Z", "message": "<p>nova</p>"}]}
        if c.startswith("/courses/"):
            return [self.topico(100 + i, i % 60, 2) for i in range(self.nfor)] + [self.topico(1, 1, 0) | {"is_announcement": True}] if "/11/" in c else []
        lista = [{"id": i, "subject": f"C{i}", "workflow_state": "read", "last_message": "x https://pucminas.instructure.com/files/8/download?verifier=segredo", "last_message_at": f"2026-01-{1 + i // 24:02}T{i % 24:02}:00:00Z",
                  "audience": [7], "avatar_url": "http://foto", "context_name": "Curso A", "context_code": "course_11",
                  "participants": [{"id": 7, "name": "Ana", "full_name": "Ana", "pronouns": None, "email": "a@b"}]} for i in range(self.nconv)]
        if c.startswith("/conversations?"):
            return lista
        n = int(c.split("/")[2].split("?")[0])
        return {**lista[n], "messages": [{"id": 1, "author_id": 7, "created_at": "2026-01-01T00:00:00Z", "body": "oi https://pucminas.instructure.com/files/7/download?verifier=segredo", "generated": False, "attachments": [],
                                          "media_comment": {"display_name": "voz.mp4", "url": "https://x/voz"}, "forwarded_messages": [], "participating_user_ids": [7]}]}

def test_nada_marca_como_lido():
    c = CanvasFalso(conversas=75)
    avisos.coletar(c)
    de_conversa = [p for p in c.pedidos if "conversations" in p]
    assert len(de_conversa) == 61 and all("auto_mark_as_read=false" in p for p in de_conversa)
    assert not [p for p in c.pedidos if "/read" in p or "mark_all" in p]

def test_corta_nas_mais_recentes():
    c = CanvasFalso(conversas=75, foruns=50)
    b = avisos.coletar(c)
    abertas = {int(p.split("/")[2].split("?")[0]) for p in c.pedidos if p.startswith("/conversations/")}
    assert abertas == set(range(15, 75)) and b["conversas"]["total"] == 75 and len(b["conversas"]["itens"]) == 60
    vistos = {int(p.split("/")[4]) for p in c.pedidos if "/view?" in p}
    assert vistos == set(range(110, 150))
    r = avisos.montar(b)
    assert r["conversas"] == {"total": 75, "lidas": 60} and r["respostas"] == {"total": 50, "lidas": 40}
    assert item(r, "forum-100")["partes"] == [] and item(r, "forum-100")["respostas"] == 2

def test_um_pedido_de_avisos_por_curso():
    c = CanvasFalso()
    avisos.coletar(c)
    a = [p for p in c.pedidos if p.startswith("/announcements")]
    assert len(a) == 2 and all(p.count("context_codes[]=course_") == 1 and "start_date=" in p and "end_date=" in p for p in a)

def test_guarda_so_o_que_usa():
    texto = json.dumps(avisos.coletar(CanvasFalso()))
    assert not [x for x in ("foto", "a@b", "segredo", "avatar", "full_name", "pronouns", "verifier") if x in texto]

def test_resposta_nova_entra_na_arvore():
    r = avisos.montar(avisos.coletar(CanvasFalso(foruns=1)))
    f = item(r, "forum-100")
    assert [(p["texto"], p["nivel"], p["autor"]) for p in f["partes"]] == [("corrigida", 0, "Ana"), ("Resposta apagada", 1, None), ("nova", 2, None)]
    assert [i["id"] for i in r["itens"]].count("forum-1") == 0, "aviso não se repete como fórum"
    assert item(r, "mensagem-1")["partes"][0]["anexos"] == [{"nome": "voz.mp4", "url": "https://x/voz"}]

def test_canvas_que_nao_abre_nada():
    r = avisos.montar(avisos.coletar(CanvasFalso(fechados=("announcements", "discussion_topics", "conversations"))))
    assert r["itens"] == [] and r["fechados"] == {"avisos": 2, "foruns": 2, "mensagens": 0, "respostas": 0} and r["conversas"]["total"] is None
    r = avisos.montar(avisos.coletar(CanvasFalso(fechados=("/conversations/", "/view"))))
    assert r["fechados"] == {"avisos": 0, "foruns": 0, "mensagens": 3, "respostas": 2}

def test_respostas_ainda_em_montagem_nao_derrubam_o_resto():
    b = avisos.coletar(CanvasFalso(foruns=3, montando=("/101/view",)))
    assert b["pendentes"] == [101] and "101" not in b["respostas"]
    r = avisos.montar(b)
    assert r["pendentes"] == 1 and r["fechados"]["respostas"] == 0 and r["respostas"] == {"total": 3, "lidas": 2}
    assert item(r, "forum-101")["pendente"] and item(r, "forum-101")["partes"] == [] and not item(r, "forum-100")["pendente"]

def test_nenhum_endereco_com_acesso_temporario(tela):
    texto = json.dumps(tela)
    assert "verifier" not in texto and "segredo" not in texto, "cópia antiga também sai limpa"
    assert item(tela, "mensagem-301")["texto"].startswith("Fechado! O texto está em https://pucminas.instructure.com/files/904 e o convite em https://exemplo.invalid/entrar?token=abc")
    assert "Imagem: mapa da sala" in item(tela, "aviso-102")["html"]

def test_copia_antiga_sem_pendentes():
    assert avisos.montar({k: v for k, v in BRUTO.items() if k != "pendentes"})["pendentes"] == 0
