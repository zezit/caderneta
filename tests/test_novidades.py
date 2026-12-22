"""O que mudou entre uma leitura e a seguinte: só chave nova ou detalhe diferente, nunca o que sumiu."""
import json
import pathlib
import pytest
import test_contas
from puc import app, integracoes, modulos, novidades, sync

RAIZ = pathlib.Path(__file__).parent.parent
TODAS = {n: m for n, m in integracoes.todas().items() if hasattr(m, "novidades")}
servidor = test_contas.servidor

def vistas(n):
    return {c: v["detalhe"] for c, v in n.items()}

def montado(nome):
    return TODAS[nome].montar(json.loads((RAIZ / "tests/amostras" / f"{nome}.json").read_text(encoding="utf-8")))

class M:
    """Integração de mentira: cada item é [chave, detalhe]."""
    SISTEMA, TITULO, ORIGEM, LISTA = "canvas", "T", "O", "itens"
    def __init__(self, itens, sistema="canvas"): self.itens, self.SISTEMA = itens, sistema
    def coletar(self, cliente): return self.itens
    def montar(self, bruto): return {"itens": bruto}
    def novidades(self, resultado):
        return {c: {"tipo": "aviso", "titulo": c, "curso": None, "detalhe": d, "tela": "avisos", "item": c} for c, d in resultado["itens"]}

def rodar(pasta, **lista):
    st = modulos.atualizar(pasta, {"canvas": None, "sga": None}, lista=lista)
    return st, novidades.ler(pasta)["itens"]

def nova(chave, sistema="canvas", quando="2026-12-01T08:00:00"):
    return {"chave": chave, "sistema": sistema, "quando": quando}

# ---------- comparação ----------
def test_so_o_que_apareceu_ou_mudou(tmp_path):
    assert rodar(tmp_path, a=M([["x", "1"], ["y", "1"]]))[1] == [], "a primeira leitura seria tudo"
    _, itens = rodar(tmp_path, a=M([["x", "1"], ["y", "2"], ["z", ""]]))
    assert [(i["chave"], i["mudou"], i["antes"], i["detalhe"]) for i in itens] == [("y", True, "1", "2"), ("z", False, None, "")]
    assert itens[0]["sistema"] == "canvas" and itens[0]["tela"] == "avisos" and len({i["quando"] for i in itens}) == 1
    assert rodar(tmp_path, a=M([["x", "1"]]))[1] == itens, "o que sumiu não é novidade, e o que já foi visto fica"

def test_leitura_vazia_ou_com_erro_nao_gera(tmp_path):
    rodar(tmp_path, a=M([["x", "1"]]))
    st, itens = rodar(tmp_path, a=M([]))
    assert st["a"]["mantida"] and itens == []
    assert rodar(tmp_path, a=M([["x", "1"]]))[1] == [], "a volta depois da leitura vazia também não"

def test_uma_atualizacao_tem_um_momento_so_e_a_mais_nova_vem_primeiro(tmp_path):
    novidades.guardar(tmp_path, [nova("velha")])
    rodar(tmp_path, a=M([["x", ""]]), b=M([["p", ""]]))
    _, itens = rodar(tmp_path, a=M([["x", ""], ["y", ""]]), b=M([["p", ""], ["q", ""]]))
    assert [i["chave"] for i in itens] == ["y", "q", "velha"] and itens[0]["quando"] == itens[1]["quando"] > itens[2]["quando"]

def test_comparar_que_falha_nao_estraga_a_copia(tmp_path):
    class Ruim(M):
        def novidades(self, resultado): raise KeyError("campo")
    rodar(tmp_path, a=M([["x", ""]]))
    st, itens = rodar(tmp_path, a=Ruim([["x", ""], ["y", ""]]))
    assert st["a"]["ok"] and "comparar" in st["a"]["mensagem"] and itens == []
    assert len(json.loads((tmp_path / "modulos/a.json").read_text())["itens"]) == 2

def test_integracao_sem_novidades_continua_valendo(tmp_path):
    class Muda:
        SISTEMA, LISTA, coletar, montar = "canvas", "itens", staticmethod(lambda c: [1]), staticmethod(lambda b: {"itens": b})
    rodar(tmp_path, a=Muda)
    st, itens = rodar(tmp_path, a=Muda)
    assert st["a"] == {"ok": True, "quando": st["a"]["quando"], "mensagem": ""} and itens == []

# ---------- arquivo ----------
def test_guarda_no_maximo_300(tmp_path):
    novidades.guardar(tmp_path, [nova(str(n)) for n in range(299)])
    novidades.guardar(tmp_path, [nova("a"), nova("b")])
    itens = novidades.ler(tmp_path)["itens"]
    assert len(itens) == 300 and [i["chave"] for i in itens[:3]] == ["a", "b", "0"] and itens[-1]["chave"] == "297"
    assert not list(tmp_path.glob("*.tmp"))

def test_arquivo_estragado_vale_como_vazio(tmp_path):
    (tmp_path / "novidades.json").write_text("{")
    assert novidades.ler(tmp_path) == {"itens": []}

@pytest.mark.parametrize("sistema, fica", [("canvas", "s"), ("sga", "c")])
def test_troca_de_conta_leva_so_as_do_sistema(tmp_path, sistema, fica):
    novidades.guardar(tmp_path, [nova("c"), nova("s", "sga")])
    app.ao_salvar(tmp_path, {}, {sistema})
    assert [i["chave"] for i in novidades.ler(tmp_path)["itens"]] == [fica]

def test_rota(servidor):
    base, _, _, env = servidor
    assert json.loads(test_contas.pedir(base + "/api/novidades")[1]) == {"itens": []}
    novidades.guardar(env.parent, [nova("c")])
    codigo, corpo = test_contas.pedir(base + "/api/novidades")
    assert codigo == 200 and json.loads(corpo)["itens"][0]["chave"] == "c"
    assert test_contas.pedir(base + "/api/novidades", cabecalhos={"Host": "malicioso.example"})[0] == 403

# ---------- o que cada integração declara ----------
def test_quem_declara():
    assert set(TODAS) >= {"avisos", "faltas", "hoje", "materiais", "notas", "provas"} and "arquivo" not in TODAS

@pytest.mark.parametrize("nome", TODAS)
def test_contrato(nome):
    resultado = montado(nome)
    antes = json.dumps(resultado, sort_keys=True)
    n = TODAS[nome].novidades(resultado)
    assert n and json.dumps(resultado, sort_keys=True) == antes, "função pura"
    textos = (RAIZ / "web/telas/novidades.js").read_text(encoding="utf-8")
    for chave, v in json.loads(json.dumps(n)).items():
        assert f"{v['tipo']}: " in textos, "a tela Novidades precisa saber o nome deste tipo"
        assert isinstance(chave, str) and set(v) - {"avanca"} == {"tipo", "titulo", "curso", "detalhe", "tela", "item"}
        assert isinstance(v["detalhe"], str) and v["titulo"] and (RAIZ / "web/telas" / f"{v['tela']}.js").exists()
    assert novidades.comparar(vistas(n), TODAS[nome].novidades(json.loads(antes))) == []

def aviso(id, tipo, **resto):
    return {"id": f"{tipo}-{id}", "tipo": tipo, "titulo": "T", "curso": None, "quando": "2026-12-20T10:00", "pessoas": ["Ana"], "partes": [], "respostas": 0, **resto}

def declara(nome, chave, *itens):
    return TODAS[nome].novidades({chave: list(itens)})

def test_avisos_mensagens_e_foruns():
    fala = lambda autor, dia: {"autor": autor, "quando": f"2026-12-{dia}T10:00"}
    n = declara("avisos", "itens", aviso(1, "aviso"), aviso(2, "mensagem", partes=[fala("Ana", 10), fala("Eu", 20)]), aviso(3, "mensagem"),
                aviso(4, "mensagem", partes=[fala("Eu", 20)]), aviso(5, "forum"), aviso(6, "forum", respostas=2))
    assert {c: (v["tipo"], v["detalhe"]) for c, v in n.items()} == {
        "aviso-1": ("aviso", ""), "mensagem-2": ("mensagem", "2026-12-10T10:00"),       # a resposta da própria pessoa não é novidade
        "mensagem-3": ("mensagem", "2026-12-20T10:00"), "forum-6": ("resposta", "2026-12-20T10:00")}

def test_nota_lancada_com_o_valor_e_sem_a_parcial():
    a = lambda id, **r: {"id": id, "nome": "Lista", "nota": None, "conceito": None, **r}
    n = declara("notas", "cursos", {"id": 9, "nome": "C", "atividades": [a(1, nota=8.0), a(2), a(3, nota=5, conceito="complete"), a(4, conceito="A")]})
    assert {c: v["detalhe"] for c, v in n.items()} == {"nota-1": "8", "nota-3": "complete", "nota-4": "A"} and n["nota-1"]["item"] == [9, 1]
    assert declara("notas", "cursos", {"id": 9, "nome": "C", "atividades": [a(1, nota=8)]})["nota-1"]["detalhe"] == "8"

def test_faltas_do_sga():
    d = lambda faltas: {"disciplinas": [{"nome": "Redes", "turma": "1.1", "ano": 2026, "semestre": 2, "faltas": faltas}]}
    f = TODAS["faltas"].novidades
    assert f(d(0)) == {}
    r = novidades.comparar(vistas(f(d(2))), f(d(4)))
    assert [(i["tipo"], i["antes"], i["detalhe"], i["tela"], i["item"]) for i in r] == [("falta", "2", "4", "notas", "1.1 Redes")]

def test_material_fechado_so_conta_quando_abre():
    curso = {"id": 7, "nome": "C", "paginas": [{"id": "a", "titulo": "A", "quando": "2026-01-01T10:00", "falta": ""}, {"id": "b", "titulo": "B", "quando": None, "falta": "fechada"}],
             "arquivos": [{"id": 1, "nome": "x.pdf", "bloqueado": False}, {"id": 2, "nome": "y.pdf", "bloqueado": True}],
             "modulos": [{"itens": [{"tipo": t, "titulo": t, "alvo": "https://x.example", "bloqueado": False} for t in ("link", "tarefa", "titulo", "arquivo")]}]}
    n = declara("materiais", "cursos", curso)
    assert {c: v["tipo"] for c, v in n.items()} == {"arquivo-1": "arquivo", "pagina-7-a": "pagina", "link-7-https://x.example": "link"}
    assert n["arquivo-1"]["item"] == {"curso": 7, "arquivo": 1, "nome": "x.pdf"} and n["pagina-7-a"]["item"] == {"curso": 7, "pagina": "a"}

def test_tarefa_e_prova_nao_saem_duas_vezes():
    """Pelo título: o que é prova fica com Provas; o resto, com Hoje. Evento e teste sem tarefa só existem por inteiro em Provas."""
    h = lambda id, tipo, titulo: {"id": id, "tipo": tipo, "titulo": titulo, "curso": "C", "quando": "2026-12-20T10:00"}
    p = lambda id, tipo, titulo, situacao="pendente": {"id": id, "tipo": tipo, "titulo": titulo, "curso": "C", "inicio": "2026-12-20T10:00", "situacao": situacao}
    hoje = declara("hoje", "itens", h("assignment-1", "tarefa", "Lista"), h("assignment-2", "teste", "Prova 1"), h("assignment-3", "teste", "Pesquisa de avaliação"),
                   h("quiz-9", "teste", "Treino"), h("calendar_event-5", "evento", "Aula"), h("planner_note-6", "anotacao", "Minha"), h("assignment-4", "teste", "Teste"))
    provas = declara("provas", "eventos", p("tarefa-1", "entrega", "Lista"), p("teste-2", "prova", "Prova 1"), p("teste-3", "entrega", "Pesquisa de avaliação"),
                     p("teste-9", "teste", "Treino", None), p("evento-5", "evento", "Aula"), p("teste-4", "teste", "Teste"))
    assert {v["titulo"] for v in hoje.values()} == {"Lista", "Teste"}
    assert {v["titulo"]: v["tipo"] for v in provas.values()} == {"Prova 1": "prova", "Pesquisa de avaliação": "tarefa", "Treino": "tarefa", "Aula": "evento"}
    assert hoje["assignment-1"]["detalhe"] == "2026-12-20T10:00" and provas["teste-2"]["detalhe"] == "2026-12-20T10:00"

# ---------- o que a revisão achou ----------
class Datada(M):
    def novidades(self, resultado):
        return {c: {**n, "avanca": True} for c, n in super().novidades(resultado).items()}

def test_parte_que_fecha_e_reabre_nao_vira_novidade(tmp_path):
    tudo = [["x", "1"], ["y", "1"], ["z", "1"]]
    rodar(tmp_path, a=M(tudo))
    rodar(tmp_path, a=M(tudo[:1]))
    assert rodar(tmp_path, a=M(tudo))[1] == []
    assert [i["antes"] for i in rodar(tmp_path, a=M([["x", "1"], ["y", "2"]]))[1]] == ["1"]

def test_fechar_o_app_no_meio_nao_perde(tmp_path):
    class Cai(M):
        def coletar(self, cliente): raise KeyboardInterrupt
    rodar(tmp_path, a=M([["x", ""]]))
    with pytest.raises(KeyboardInterrupt):
        rodar(tmp_path, a=M([["x", ""], ["y", ""]]), b=Cai([]))
    assert novidades.ler(tmp_path)["itens"] == [], "a tela não mostra atualização pela metade"
    assert [i["chave"] for i in rodar(tmp_path, a=M([["x", ""], ["y", ""]]))[1]] == ["y"]

def test_conversa_so_conta_quando_a_data_avanca(tmp_path):
    rodar(tmp_path, a=Datada([["c1", "2026-12-20T10:00"], ["c2", "2026-12-10T10:00"]]))
    _, itens = rodar(tmp_path, a=Datada([["c1", "2026-12-10T10:00"], ["c2", "2026-12-10T10:00"], ["antiga", "2026-02-01T10:00"]]))
    assert itens == [], "data que recua e conversa antiga que entrou no limite"
    _, itens = rodar(tmp_path, a=Datada([["c2", "2026-12-21T10:00"], ["c3", "2026-12-21T11:00"]]))
    assert [(i["chave"], i["mudou"]) for i in itens] == [("c2", True), ("c3", False)] and "avanca" not in itens[0]

def test_muito_material_nao_apaga_as_notas(tmp_path):
    novidades.guardar(tmp_path, [{**nova("nota-velha"), "tela": "notas"}])
    novidades.guardar(tmp_path, [{**nova(f"arquivo-{n}"), "tela": "materiais"} for n in range(320)] + [{**nova("nota"), "tela": "notas"}])
    chaves = [i["chave"] for i in novidades.ler(tmp_path)["itens"]]
    assert len(chaves) == 300 and {"nota", "nota-velha"} <= set(chaves)

def test_troca_de_conta_esquece_o_que_ja_foi_visto(tmp_path):
    rodar(tmp_path, hoje=M([["x", ""]]), faltas=M([["s", ""]], "sga"))
    app.ao_salvar(tmp_path, {}, {"canvas"})
    assert rodar(tmp_path, hoje=M([["outra", ""]]), faltas=M([["s", ""], ["t", ""]], "sga"))[1][0]["chave"] == "t"
    assert len(novidades.ler(tmp_path)["itens"]) == 1

def test_a_propria_resposta_no_forum_nao_e_novidade():
    parte = lambda meu, dia: {"autor": "A", "quando": f"2026-12-{dia}T10:00", "nivel": 0, "texto": "", "anexos": [], "meu": meu}
    f = lambda partes: {"itens": [{"id": "forum-1", "tipo": "forum", "titulo": "F", "curso": "C", "quando": "2026-12-20T10:00", "respostas": len(partes), "partes": partes}]}
    ver = lambda partes: TODAS["avisos"].novidades(f(partes))
    assert ver([parte(True, 20)]) == {}
    assert ver([parte(False, 10), parte(True, 20)])["forum-1"]["detalhe"] == "2026-12-10T10:00"

def test_prova_sem_data_sai_em_hoje_e_evento_pessoal_nao_sai():
    i = {"id": "assignment-1", "tipo": "tarefa", "titulo": "Prova 1", "curso": "C", "quando": None}
    assert list(TODAS["hoje"].novidades({"itens": [i]})) == ["assignment-1"]
    assert TODAS["hoje"].novidades({"itens": [{**i, "quando": "2026-12-20T10:00"}]}) == {}
    e = {"id": "evento-1", "tipo": "evento", "titulo": "Dentista", "curso": None, "inicio": "2026-12-20T10:00", "situacao": None}
    assert TODAS["provas"].novidades({"eventos": [e]}) == {} and TODAS["provas"].novidades({"eventos": [{**e, "curso": "C"}]})
