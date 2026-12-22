import json, pathlib, stat, threading, urllib.error, urllib.request
import pytest
from puc import contas, server
from puc.collect.canvas import Canvas, HOST
from puc.sync import ErroColeta

SENHA = ' se#nha "com" =aspas\' '

def test_salva_so_para_o_dono_e_le_de_volta_igual(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# meu\nSGA_MODALIDADE=9\nSGA_SENHA=antiga\n")
    contas.salvar(env, {"sga_usuario": "123", "sga_senha": SENHA})
    lido = contas.ler_env(env)
    assert (lido["SGA_USUARIO"], lido["SGA_SENHA"], lido["SGA_MODALIDADE"]) == ("123", SENHA, "9")
    assert env.read_text().startswith("# meu\n")
    assert stat.S_IMODE(env.stat().st_mode) == 0o600

def test_campo_vazio_mantem_o_que_estava(tmp_path):
    env = tmp_path / ".env"
    contas.salvar(env, {"sga_usuario": "123", "sga_senha": "s"})
    antes = env.stat().st_mtime_ns
    contas.salvar(env, {"sga_usuario": "123", "sga_senha": ""})
    assert contas.ler_env(env)["SGA_SENHA"] == "s"
    assert env.stat().st_mtime_ns == antes        # sem mudança, a recusa anterior continua valendo

@pytest.mark.parametrize("ruim", [{"sga_senha": "a\nCANVAS_TOKEN=x"}, {"sga_senha": 1}, {"canvas_token": "x"}, []])
def test_recusa_entrada_invalida(tmp_path, ruim):
    with pytest.raises(ValueError):
        contas.salvar(tmp_path / ".env", ruim)
    assert not (tmp_path / ".env").exists()

def test_resumo_nunca_traz_senha(tmp_path):
    env = tmp_path / ".env"
    contas.salvar(env, {"canvas_usuario": "a@b", "canvas_senha": "segredo"})
    r = contas.resumo(env)
    assert r == {"sga": {"usuario": "", "senha_salva": False}, "canvas": {"usuario": "a@b", "senha_salva": True}}
    assert "segredo" not in json.dumps(r)

@pytest.fixture
def servidor(tmp_path):
    web = pathlib.Path(__file__).parent.parent / "web"
    solta, chamadas = threading.Event(), []
    def conectar():
        chamadas.append(1)
        solta.wait(5)
    s = server.criar(tmp_path, web, lambda: None, porta=0, env=tmp_path / ".env", conectar=conectar)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}", solta, chamadas, tmp_path / ".env"
    solta.set()
    s.shutdown()

def pedir(url, corpo=None, cabecalhos={"X-PUC": "1"}, metodo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=dados, headers=cabecalhos, method=metodo)) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()

def test_contas_pelo_servidor(servidor):
    base, _, _, env = servidor
    corpo = {"sga_usuario": "123", "sga_senha": "segredo"}
    assert pedir(base + "/api/contas", corpo, {})[0] == 403
    assert pedir(base + "/api/contas", corpo, {"X-PUC": "1", "Host": "malicioso.example"})[0] == 403
    assert not env.exists()
    assert pedir(base + "/api/contas", corpo)[0] == 204
    codigo, resposta = pedir(base + "/api/contas")
    assert codigo == 200 and b"segredo" not in resposta and json.loads(resposta)["sga"]["senha_salva"]
    assert pedir(base + "/api/contas", {"sga_senha": "x" * 9000})[0] == 400

def test_uma_tarefa_por_vez(servidor):
    base, solta, chamadas, _ = servidor
    assert pedir(base + "/api/canvas", metodo="POST")[0] == 202
    assert json.loads(pedir(base + "/api/status")[1])["tarefa"] == "canvas"
    assert pedir(base + "/api/sync", metodo="POST")[0] == 409
    assert pedir(base + "/api/contas", {"sga_senha": "s"})[0] == 409
    solta.set()
    assert chamadas == [1]

class Janela:
    def __init__(self, urls):
        self.urls, self.url = list(urls), urls[0]
    def goto(self, *a, **k): pass
    def is_closed(self): return self.url == "fechada"
    def wait_for_timeout(self, ms):
        if len(self.urls) > 1:
            self.urls.pop(0)
        self.url = self.urls[0]

class CanvasDeTeste(Canvas):
    consultas = 0
    def preencher_login(self, pagina): return False
    def conectado(self):
        self.consultas += 1
        return True

def test_espera_a_pessoa_terminar_o_login():
    c = CanvasDeTeste(None, {})
    c.login_na_janela(Janela(["https://login.microsoftonline.com/x", f"{HOST}/login/saml", f"{HOST}/?login_success=1"]), limite=10)
    assert c.consultas == 1          # só pergunta ao Canvas depois de a janela voltar para ele

@pytest.mark.parametrize("urls, trecho", [(["https://login.microsoftonline.com/x"], "a tempo"), (["https://login.microsoftonline.com/x", "fechada"], "fechada")])
def test_login_que_nao_termina(urls, trecho):
    with pytest.raises(ErroColeta, match=trecho):
        CanvasDeTeste(None, {}).login_na_janela(Janela(urls), limite=3)

def test_salvar_diz_quais_usuarios_mudaram(tmp_path):
    env = tmp_path / ".env"
    assert contas.salvar(env, {"sga_usuario": "A", "sga_senha": "s"}) == set()
    assert contas.salvar(env, {"sga_usuario": "A", "canvas_usuario": "a@b"}) == set()
    assert contas.salvar(env, {"sga_usuario": "B"}) == {"sga"}
