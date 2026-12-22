import json, pathlib, threading, urllib.error, urllib.request
import pytest
from puc import sync, server

def parsers_falsos():
    def ler(caminho):
        texto = pathlib.Path(caminho).read_text()
        if texto == "ruim": raise ValueError("conteúdo inválido")
        return texto
    return {f: ler for f in sync.ARQUIVOS}

def grava(texto):
    return lambda destino: destino.write_text(texto)

def falha(destino):
    raise sync.ErroColeta("O SGA recusou o login")

def test_fonte_que_falha_mantem_o_bruto_anterior(tmp_path):
    ok = {f: grava("v1") for f in sync.ARQUIVOS}
    montar = lambda brutos: {"v": brutos["curriculo"] + brutos["sga_turmas"]}
    sync.rodar(tmp_path, ok, montar, parsers_falsos())
    antes = sync.ler_status(tmp_path)["curriculo"]["quando"]
    st = sync.rodar(tmp_path, {**ok, "curriculo": falha, "sga_turmas": grava("ruim"), "humanidades": grava("v2")}, montar, parsers_falsos())
    assert (tmp_path / "raw" / sync.ARQUIVOS["curriculo"]).read_text() == "v1"
    assert (tmp_path / "raw" / sync.ARQUIVOS["sga_turmas"]).read_text() == "v1"
    assert (tmp_path / "raw" / sync.ARQUIVOS["humanidades"]).read_text() == "v2"
    assert st["curriculo"] == {"ok": False, "quando": antes, "mensagem": "O SGA recusou o login"}
    assert st["sga_turmas"]["ok"] is False and st["humanidades"]["ok"] is True
    assert json.loads((tmp_path / "dados.json").read_text()) == {"v": "v1v1"}

def test_montagem_que_falha_nao_apaga_os_dados(tmp_path):
    (tmp_path / "dados.json").write_text('{"v": 1}')
    def quebra(brutos): raise ValueError("currículo vazio")
    with pytest.raises(ValueError):
        sync.rodar(tmp_path, {f: grava("x") for f in sync.ARQUIVOS}, quebra, parsers_falsos())
    assert json.loads((tmp_path / "dados.json").read_text()) == {"v": 1}

def test_queda_brusca_de_turmas_e_recusada(tmp_path):
    parsers = {f: (lambda c: pathlib.Path(c).read_text().split()) for f in sync.ARQUIVOS}
    montar = lambda b: {"n": len(b["sga_turmas"])}
    sync.rodar(tmp_path, {"sga_turmas": grava("a b c d e f")}, montar, parsers)
    st = sync.rodar(tmp_path, {"sga_turmas": grava("a")}, montar, parsers)
    assert st["sga_turmas"]["ok"] is False
    assert json.loads((tmp_path / "dados.json").read_text()) == {"n": 6}

def test_montagem_recusada_nao_troca_a_copia_bruta(tmp_path):
    sync.rodar(tmp_path, {f: grava("v1") for f in sync.ARQUIVOS}, lambda b: {}, parsers_falsos())
    def quebra(brutos): raise ValueError("currículo incoerente")
    with pytest.raises(ValueError):
        sync.rodar(tmp_path, {f: grava("v2") for f in sync.ARQUIVOS}, quebra, parsers_falsos())
    assert (tmp_path / "raw" / sync.ARQUIVOS["curriculo"]).read_text() == "v1"
    assert sync.ler_status(tmp_path)["curriculo"]["ok"] is False

@pytest.fixture
def base(tmp_path):
    web = pathlib.Path(__file__).parent.parent / "web"
    s = server.criar(tmp_path, web, lambda: None, porta=0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()

def status(url, **kw):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, **kw)) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code

def test_servidor(base):
    assert status(base + "/") == 200 == status(base + "/busca.js")
    assert status(base + "/api/dados") == 404
    assert status(base + "/api/status") == 200
    assert status(base + "/../.env") == 404
    assert status(base + "/api/status", headers={"Host": "malicioso.example"}) == 403
    assert status(base + "/api/sync", method="POST") == 403
    assert status(base + "/api/sync", method="POST", headers={"X-PUC": "1"}) == 202
