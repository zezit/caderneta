import json
import pytest
from puc.collect.canvas import Canvas
from puc.collect.sga import SGA
from puc.sync import ErroColeta

class Resposta:
    def __init__(self, status, corpo=None):
        self.status, self.ok, self.headers, self._corpo = status, status == 200, {}, corpo
    def text(self): return json.dumps(self._corpo)

class CanvasFalso(Canvas):
    def __init__(self, rotas):
        super().__init__(None, {}, perfil=lambda: {"curso": "Ciência da Computação"})
        self.rotas = rotas
    def _pedir(self, caminho):
        chave = next((k for k in self.rotas if k in caminho), None)
        return Resposta(*self.rotas[chave]) if chave else Resposta(404)
    def _buscar(self, caminhos):
        respostas = {c: self._pedir(c) for c in caminhos}
        return {c: {"status": r.status, "corpo": r._corpo} for c, r in respostas.items()}

def rotas(**extra):
    return {"/users/self": (200, {}), "/courses?": (200, [{"id": 7, "name": "Coordenação Ciência da Computação"}]),
            "front_page": (200, {"body": ""}), "/announcements": (200, []), "/modules?": (200, [{"id": 1}]),
            "/items": (200, [{"type": "File", "content_id": 1}, {"type": "File", "content_id": 2}]), **extra}

def arq(nome, quando): return (200, {"display_name": nome, "updated_at": quando, "url": "u/" + nome})

def test_erro_do_canvas_nao_vira_arquivo_antigo():
    c = CanvasFalso(rotas(**{"/files/1": arq("cc-coreu-manhã.pdf", "2025"), "/files/2": (500, None)}))
    with pytest.raises(ErroColeta):
        c.arquivos()

def test_arquivo_bloqueado_e_ignorado():
    c = CanvasFalso(rotas(**{"/files/1": arq("cc-coreu-manhã.pdf", "2025"), "/files/2": (403, None)}))
    assert [a["display_name"] for a in c.arquivos()] == ["cc-coreu-manhã.pdf"]

def test_planilha_do_semestre_mais_novo_mesmo_se_a_antiga_foi_editada_depois():
    c = CanvasFalso(rotas(**{"/files/1": arq("Grade de horários - Culturas 2-2026.xlsx", "2027-03"), "/files/2": arq("Grade de horários - Culturas 1-2027.xlsx", "2026-12")}))
    assert c.escolher(r"CULTURAS")["display_name"].endswith("1-2027.xlsx")

class Pagina:
    def __init__(self, contador, travar):
        self.url, self.contador, self.travar = "x/pgAln_LoginSSL.html", contador, travar
    def goto(self, *a, **k): pass
    def wait_for_timeout(self, ms):
        if self.travar and self.contador: raise TimeoutError("demorou")
    def select_option(self, *a): pass
    def fill(self, *a): pass
    def click(self, *a): self.contador.append(1)

class Contexto:
    def __init__(self, travar=False): self.envios, self.travar = [], travar
    def new_page(self): return Pagina(self.envios, self.travar)

ENV = {"SGA_USUARIO": "u", "SGA_SENHA": "s"}

@pytest.mark.parametrize("travar", [False, True])
def test_senha_e_enviada_uma_vez_por_execucao(travar, tmp_path):
    ctx = Contexto(travar)
    sga = SGA(ctx, ENV, tmp_path / "recusa")
    for _ in range(2):
        with pytest.raises(Exception):
            sga.entrar()
    assert len(ctx.envios) == 1

def test_senha_recusada_so_volta_a_ser_enviada_se_mudar(tmp_path):
    ctx = Contexto()
    for senha in ("errada", "errada", "outra"):
        with pytest.raises(ErroColeta):
            SGA(ctx, {**ENV, "SGA_SENHA": senha}, tmp_path / "recusa").entrar()
    assert len(ctx.envios) == 2
    assert "outra" not in (tmp_path / "recusa").read_text()

def test_lote_mantem_a_ordem_pedida_e_nao_repete():
    c = CanvasFalso(rotas(**{"/files/1": (200, {"a": 1}), "/files/2": (404, None)}))
    assert list(c.lote(["/files/2", "/files/1", "/files/2"]).items()) == [("/files/2", None), ("/files/1", {"a": 1})]
    assert c.lote([]) == {}

def test_mais_de_uma_coordenacao_sem_campus_nao_vira_palpite():
    dois = [{"id": n, "name": f"Coordenação Ciência da Computação {n}"} for n in (7, 8)]
    with pytest.raises(ErroColeta):
        CanvasFalso(rotas(**{"/courses?": (200, dois)})).arquivos()

def test_401_de_um_item_e_item_fechado_mas_sessao_caida_interrompe():
    r = rotas(**{"/files/1": (200, {"a": 1}), "/files/2": (401, None)})
    assert CanvasFalso(r).lote(["/files/1", "/files/2"]) == {"/files/1": {"a": 1}, "/files/2": None}

    class Caiu(CanvasFalso):
        def entrar(self): pass
    with pytest.raises(ErroColeta, match="sessão"):
        Caiu({**r, "/users/self": (401, None)}).lote(["/files/1", "/files/2"])

def test_lote_so_tolera_o_que_foi_pedido():
    c = CanvasFalso(rotas(**{"/files/1": (200, {"a": 1}), "/files/2": (503, None), "/files/3": (500, None), "/files/4": (403, None)}))
    assert c.lote(["/files/1", "/files/2", "/files/4"], tolerar=(503,)) == {"/files/1": {"a": 1}, "/files/4": None}, "o tolerado fica de fora, sem virar item fechado"
    for caminhos, tolerar in ((["/files/2"], ()), (["/files/3"], (503,))):
        with pytest.raises(ErroColeta):
            c.lote(caminhos, tolerar=tolerar)

def test_lista_de_cursos_fechada_e_erro_nao_lista_vazia():
    with pytest.raises(ErroColeta):
        CanvasFalso({"/self/courses": (403, None), **rotas()}).cursos()
