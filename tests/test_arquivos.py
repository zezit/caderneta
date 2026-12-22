"""Download de arquivos do Canvas: nome, endereço, tamanho, rotas e troca de conta. Nada aqui usa a rede."""
import datetime, email.message, errno, io, json, os, pathlib, threading, urllib.error, urllib.request, urllib.response
import pytest
from puc import app, arquivos, server
from puc.collect import canvas as modulo_canvas
from puc.collect.canvas import Canvas, HOST, do_canvas
from puc.sync import ErroColeta

WEB = pathlib.Path(__file__).parent.parent / "web"

# ---------- nome ----------
@pytest.mark.parametrize("sujo, limpo", [
    ("Aula 1.pdf", "Aula 1.pdf"), ("Exercícios – lista nº 2.docx", "Exercícios – lista nº 2.docx"),
    ("../../../etc/passwd", "_.._.._etc_passwd"), ("..\\..\\a.exe", "_.._a.exe"), ("/etc/passwd", "_etc_passwd"),
    ("..", "arquivo-7"), (".", "arquivo-7"), ("", "arquivo-7"), ("   ", "arquivo-7"), (None, "arquivo-7"), ("\u202e\x00\r\n", "arquivo-7"),
    (".bashrc", "bashrc"), ("a\x00b\r\nSet-Cookie: x.pdf", "abSet-Cookie_ x.pdf"), ("nota\u202efdp.exe", "notafdp.exe"),
    ("C:\\x|y?.txt", "C__x_y_.txt"), ("fim.pdf. . ", "fim.pdf"), ("NUL.txt", "_NUL.txt"), ("a\ud800b.pdf", "ab.pdf")])
def test_nome_seguro(sujo, limpo):
    assert arquivos.nome_seguro(sujo, 7) == limpo

@pytest.mark.parametrize("longo", ["a" * 900 + ".pdf", "ç" * 900 + ".pdf", "x." + "e" * 900, "\U0001f600" * 300 + ".pdf"])
def test_nome_longo_cabe_no_disco(longo, tmp_path):
    nome = arquivos.nome_seguro(longo, 7)
    assert len(nome.encode()) <= 180 and (nome.endswith(".pdf") or longo.startswith("x."))
    (tmp_path / nome).write_text("ok")

# ---------- endereço ----------
@pytest.mark.parametrize("url, vale", [
    (HOST + "/files/1/download?verifier=x", True), ("https://inst-fs-gru-prod.inscloudgate.net/files/a/b.pdf?token=x", True),
    ("http://pucminas.instructure.com/files/1", False), ("https://malicioso.example/files/1", False),
    ("https://instructure.com.malicioso.example/", False), ("https://falsoinstructure.com/", False), ("https://pucminas.instructure.com@malicioso.example/", False),
    ("https://malicioso.example\\@pucminas.instructure.com/", False), ("https://pucminas.instructure.com:8443/", False), ("https://pucminas.instructure.com:x/", False),
    ("file:///etc/passwd", False), ("//pucminas.instructure.com/", False), ("", False), (None, False)])
def test_so_enderecos_do_canvas(url, vale):
    assert do_canvas(url) is vale

class Sessao:
    def cookies(self, url): return [{"name": "canvas_session", "value": "segredo"}] if url == HOST else []

def rede(monkeypatch, rotas):
    """Troca só o transporte https: redirecionamento e cabeçalhos são os de verdade."""
    pedidos = []
    def https_open(self, req):
        pedidos.append((req.full_url, dict(req.header_items())))
        codigo, destino, corpo = rotas[req.full_url]
        h = email.message.Message()
        if destino: h["Location"] = destino
        r = urllib.response.addinfourl(io.BytesIO(corpo), h, req.full_url, codigo)
        r.msg = ""
        return r
    monkeypatch.setattr(modulo_canvas.urllib.request.HTTPSHandler, "https_open", https_open)
    return pedidos

def test_a_sessao_vai_so_para_o_canvas(monkeypatch):
    fora = "https://inst-fs-gru-prod.inscloudgate.net/files/a.pdf?token=t"
    pedidos = rede(monkeypatch, {HOST + "/files/1/download": (302, fora, b""), fora: (200, None, b"conteudo")})
    with Canvas(Sessao(), {"CANVAS_TOKEN": "tk"}).abrir(HOST + "/files/1/download") as r:
        assert r.read() == b"conteudo"
    assert "segredo" in str(pedidos[0]) and "tk" in str(pedidos[0])
    assert "segredo" not in str(pedidos[1]) and "Authorization" not in str(pedidos[1])

@pytest.mark.parametrize("destino", ["https://malicioso.example/a.pdf", "http://pucminas.instructure.com/a.pdf"])
def test_nao_segue_para_fora_do_canvas(monkeypatch, destino):
    pedidos = rede(monkeypatch, {HOST + "/files/1/download": (302, destino, b"")})
    with pytest.raises(ErroColeta, match="fora do Canvas"):
        Canvas(Sessao(), {}).abrir(HOST + "/files/1/download")
    assert len(pedidos) == 1
    with pytest.raises(ErroColeta, match="fora do Canvas"):
        Canvas(Sessao(), {}).abrir(destino)

def test_recusa_do_canvas_tem_mensagem_sem_endereco(monkeypatch):
    rede(monkeypatch, {HOST + "/files/1/download?verifier=v": (403, None, b"")})
    with pytest.raises(ErroColeta) as e:
        Canvas(Sessao(), {}).abrir(HOST + "/files/1/download?verifier=v")
    assert "403" in str(e.value) and "verifier" not in str(e.value)

# ---------- baixar ----------
class Falso(Canvas):
    def __init__(self, itens):
        super().__init__(None, {})
        self.itens, self.abertos = itens, []
    def entrar(self): pass
    def api(self, caminho):
        i = int(caminho.rsplit("/", 1)[1])
        if i not in self.itens: return None
        nome, corpo, *mais = self.itens[i]
        return {"id": i, "display_name": nome, "size": len(corpo), "url": f"{HOST}/files/{i}/download?verifier=v", "locked_for_user": False, **(mais[0] if mais else {})}
    def abrir(self, url):
        i = int(url.split("/files/")[1].split("/")[0])
        self.abertos.append(i)
        return io.BytesIO(self.itens[i][1])

def guardados(raiz):
    return {i: {k: v for k, v in a.items() if k != "quando"} for i, a in arquivos.listar(raiz).items()}

def test_baixa_e_nao_repete(tmp_path):
    c, passos = Falso({1: ("../a.pdf", b"%PDF-1"), 2: ("b.txt", b"")}), []
    assert arquivos.baixar(c, [1, 2], tmp_path / "arquivos", passos.append) == []
    assert (tmp_path / "arquivos/1/_a.pdf").read_bytes() == b"%PDF-1"
    assert guardados(tmp_path / "arquivos") == {"1": {"nome": "_a.pdf", "tamanho": 6}, "2": {"nome": "b.txt", "tamanho": 0}}
    assert sorted(p.name for p in tmp_path.rglob("*") if p.is_file()) == ["_a.pdf", "b.txt"]
    assert passos[-1] == {"total": 2, "feitos": 2, "nome": "", "recebido": 0, "tamanho": 0, "falhas": []}
    arquivos.baixar(c, [1, 2], tmp_path / "arquivos")
    assert c.abertos == [1, 2]

def test_versao_nova_troca_a_antiga(tmp_path):
    arquivos.baixar(Falso({1: ("a.pdf", b"velho")}), [1], tmp_path)
    arquivos.baixar(Falso({1: ("b.pdf", b"mais novo")}), [1], tmp_path)
    assert guardados(tmp_path) == {"1": {"nome": "b.pdf", "tamanho": 9}}

def test_uma_falha_nao_impede_as_outras_nem_estraga_a_copia(tmp_path):
    arquivos.baixar(Falso({4: ("d.pdf", b"bom")}), [4], tmp_path)
    c = Falso({1: ("grande.mp4", b"x", {"size": arquivos.MAXIMO + 1}), 2: ("preso.pdf", b"x", {"locked_for_user": True, "url": ""}),
               4: ("d.pdf", b"cortado", {"size": 99}), 5: ("e.pdf", b"passou", {"size": 2}), 6: ("f.pdf", b"x", {"size": None}), 7: ("ok.pdf", b"ok")})
    falhas = arquivos.baixar(c, [1, 2, 3, 4, 5, 6, 7], tmp_path)
    assert [(f["id"], f["nome"]) for f in falhas] == [(1, "grande.mp4"), (2, "preso.pdf"), (3, ""), (4, "d.pdf"), (5, "e.pdf"), (6, "f.pdf")]
    assert all(f["mensagem"] and "verifier" not in f["mensagem"] for f in falhas)
    assert guardados(tmp_path) == {"4": {"nome": "d.pdf", "tamanho": 3}, "7": {"nome": "ok.pdf", "tamanho": 2}}
    assert not list(tmp_path.glob(".*"))

def test_erro_inesperado_nao_mostra_o_endereco(tmp_path):
    class Quebra(Falso):
        def abrir(self, url): raise ValueError(f"url inválida {url}")
    assert "verifier" not in str(arquivos.baixar(Quebra({1: ("a", b"x")}), [1], tmp_path))

def em(quando): return {"updated_at": quando}

def test_trocado_com_o_mesmo_tamanho_baixa_de_novo(tmp_path):
    arquivos.baixar(Falso({1: ("a.pdf", b"antes", em("2026-08-01T10:00:00Z"))}), [1], tmp_path)
    assert arquivos.listar(tmp_path)["1"]["quando"] == "2026-08-01T07:00"        # a data do Canvas, não a do download
    mesmo = Falso({1: ("a.pdf", b"antes", em("2026-08-01T10:00:00Z"))})
    arquivos.baixar(mesmo, [1], tmp_path)
    assert mesmo.abertos == []
    arquivos.baixar(Falso({1: ("a.pdf", b"agora", em("2026-08-01T10:00:01Z"))}), [1], tmp_path)
    assert (tmp_path / "1/a.pdf").read_bytes() == b"agora"

@pytest.mark.parametrize("quando, baixa", [("2026-08-01T10:00:00Z", False), ("2026-09-02T10:00:00Z", True), (None, False)])
def test_copia_de_antes_desta_versao_vale_pela_data_do_download(tmp_path, quando, baixa):
    (tmp_path / "1").mkdir()
    (tmp_path / "1/a.pdf").write_bytes(b"antes")
    download = datetime.datetime(2026, 9, 1, tzinfo=datetime.UTC).timestamp()
    os.utime(tmp_path / "1/a.pdf", (download, download))
    c = Falso({1: ("a.pdf", b"agora", em(quando))})
    assert arquivos.baixar(c, [1], tmp_path) == [] and (c.abertos == [1]) == baixa

@pytest.mark.parametrize("onde", ["ao escrever", "ao criar a pasta"])
def test_disco_cheio_para_o_lote_sem_deixar_sobra(tmp_path, monkeypatch, onde):
    arquivos.baixar(Falso({2: ("b.pdf", b"boa")}), [2], tmp_path)
    cheio = OSError(errno.ENOSPC, "No space left on device")
    class Cheio(Falso):
        def abrir(self, url):
            r = super().abrir(url)
            if self.abertos[-1] == 2:
                def ler(n): raise cheio
                return type("R", (), {"read": staticmethod(ler), "__enter__": lambda s: s, "__exit__": lambda *a: None})()
            return r
    if onde == "ao criar a pasta":
        original = pathlib.Path.mkdir
        def mkdir(self, *a, **k):
            if self.name == ".parcial-2": raise cheio
            return original(self, *a, **k)
        monkeypatch.setattr(pathlib.Path, "mkdir", mkdir)
    c, passos = Cheio({1: ("a.pdf", b"a"), 2: ("b.pdf", b"maior"), 3: ("c.pdf", b"c")}), []
    with pytest.raises(ErroColeta, match="Sem espaço em disco") as e:
        arquivos.baixar(c, [1, 2, 3], tmp_path, passos.append)
    assert "1 de 3" in str(e.value) and 3 not in c.abertos
    assert guardados(tmp_path) == {"1": {"nome": "a.pdf", "tamanho": 1}, "2": {"nome": "b.pdf", "tamanho": 3}}      # a cópia antiga fica
    assert not list(tmp_path.glob(".*"))

# ---------- rotas ----------
@pytest.fixture
def servidor(tmp_path):
    solta, pedidos = threading.Event(), []
    def baixar(ids, avisar):
        pedidos.append(ids)
        avisar({"total": len(ids), "feitos": 0, "falhas": []})
        solta.wait(5)
    s = server.criar(tmp_path, WEB, lambda: None, porta=0, baixar=baixar)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}", solta, pedidos, tmp_path
    solta.set()
    s.shutdown()

def pedir(url, corpo=None, cabecalhos={"X-PUC": "1"}):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=corpo, headers=cabecalhos)) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers

RUINS = ['', '[]', '{}', '{"ids":[]}', '{"ids":1}', '{"ids":["1"]}', '{"ids":[1.5]}', '{"ids":[true]}', '{"ids":[0]}', '{"ids":[-1]}', '{"ids":["../1"]}',
         '{"ids":[1],"x":1}', '{"ids":[1e400]}', '{"ids":[99999999999999999999]}', 'lixo', json.dumps({"ids": list(range(1, 202))}), '{"ids":[1]}' + " " * 9000]

def test_ids_invalidos(servidor):
    base, _, pedidos, _ = servidor
    assert [pedir(base + "/api/baixar", ruim.encode())[0] for ruim in RUINS] == [400] * len(RUINS)
    assert pedidos == []

def test_baixar_exige_o_cabecalho_e_roda_sozinho(servidor):
    base, _, pedidos, _ = servidor
    corpo = b'{"ids":[3,1,3]}'
    assert pedir(base + "/api/baixar", corpo, {})[0] == 403
    assert pedir(base + "/api/baixar", corpo, {"X-PUC": "1", "Host": "malicioso.example"})[0] == 403
    assert pedir(base + "/api/baixar", corpo)[0] == 202
    assert pedir(base + "/api/baixar", corpo)[0] == 409 and pedir(base + "/api/sync", b"")[0] == 409
    st = json.loads(pedir(base + "/api/status")[1])
    assert st["tarefa"] == "baixar" and st["rodando"] and st["baixar"]["total"] == 2
    assert pedidos == [[3, 1]]

def guardar(pasta, i, nome, corpo):
    (pasta / "arquivos" / str(i)).mkdir(parents=True)
    (pasta / "arquivos" / str(i) / nome).write_bytes(corpo)

def test_devolve_o_arquivo(servidor):
    base, _, _, pasta = servidor
    assert json.loads(pedir(base + "/api/arquivos")[1]) == {}
    guardar(pasta, 1, "Relatório \"final\".docx", b"PK" + b"z" * 300_000)
    guardar(pasta, 2, "pagina.pdf", b"<script>alert(1)</script>")
    guardar(pasta, 3, "ação.pdf", b"%PDF-1.7 ...")
    guardar(pasta, 4, "foto.bin", b"\x89PNG\r\n\x1a\n...")
    guardar(pasta, 5, "desenho.svg", b"<svg onload='x()'/>")
    assert {k: v for k, v in json.loads(pedir(base + "/api/arquivos")[1])["4"].items() if k != "quando"} == {"nome": "foto.bin", "tamanho": 11}
    codigo, corpo, h = pedir(base + "/api/arquivo/1")
    assert codigo == 200 and len(corpo) == 300_002 and h["Content-Type"] == "application/octet-stream"
    assert h["Content-Disposition"] == "attachment; filename*=UTF-8''Relat%C3%B3rio%20%22final%22.docx"
    for i, tipo, modo in ((2, "application/octet-stream", "attachment"), (3, "application/pdf", "inline"), (4, "image/png", "inline"), (5, "application/octet-stream", "attachment")):
        h = pedir(f"{base}/api/arquivo/{i}")[2]
        assert (h["Content-Type"], h["Content-Disposition"].split(";")[0]) == (tipo, modo)
        assert h["X-Content-Type-Options"] == "nosniff" and "default-src 'none'" in h["Content-Security-Policy"]

def test_nao_devolve_nada_fora_da_pasta(servidor):
    base, _, _, pasta = servidor
    (pasta / "dados.json").write_text("{}")
    guardar(pasta, 1, "a.pdf", b"x")
    (pasta / "arquivos/2").mkdir()
    (pasta / "arquivos/2/a").symlink_to(pasta / "dados.json")
    for ruim in ("9", "2", "../dados.json", "1/../../dados.json", "%2e%2e", "01x", "1/a.pdf", ""):
        assert pedir(f"{base}/api/arquivo/{ruim}")[0] == 404
    assert pedir(base + "/api/arquivo/1", None, {"Host": "malicioso.example"})[0] == 403

# ---------- troca de conta ----------
def test_outra_conta_do_canvas_nao_ve_os_arquivos(tmp_path):
    guardar(tmp_path, 1, "a.pdf", b"x")
    app.ao_salvar(tmp_path, {}, {"sga"})
    assert arquivos.listar(tmp_path / "arquivos")
    app.ao_salvar(tmp_path, {}, {"canvas"})
    assert arquivos.listar(tmp_path / "arquivos") == {}
    assert (tmp_path / "modulos-anteriores-canvas/arquivos/1/a.pdf").read_bytes() == b"x"
