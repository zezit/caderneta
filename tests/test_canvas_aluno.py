import json
import pytest
from puc.collect.canvas import Canvas
from puc.parsers import aluno, optativas

class Imagem:
    ok, headers = True, {"content-type": "image/png"}
    def body(self): return b"\x89PNG"

class Pedidos:
    def __init__(self): self.urls = []
    def get(self, url, **k):
        self.urls.append(url)
        return Imagem()

class Falso(Canvas):
    def __init__(self, avatar):
        super().__init__(type("C", (), {"request": Pedidos()})(), {})
        self.avatar = avatar
    def entrar(self): pass
    def api(self, caminho): return {"name": "Fulana de Tal Exemplo", "avatar_url": self.avatar, "primary_email": "nao@guardar"}

@pytest.mark.parametrize("avatar, tem_foto", [("https://x/images/thumbnails/1/abc", True), ("https://x/images/messages/avatar-50.png", False), ("", False)])
def test_nome_e_foto_do_canvas(avatar, tem_foto, tmp_path):
    Falso(avatar).aluno(tmp_path / "a.json")
    r = aluno.parse(tmp_path / "a.json")
    assert r["nome"] == "Fulana de Tal Exemplo" and r["foto"].startswith("data:image/png;base64,") == tem_foto
    assert "guardar" not in (tmp_path / "a.json").read_text()

def test_carga_por_codigo_de_turma():
    texto = """CIBERSEGURANÇA (1234)          80    5    5068.1.01-7       0    0
    LIDERANÇA (65249)      18    1    7696.1.01-1        0       0     CO:   65368 PESSOAS
    DUAS PALAVRAS          (62973)"""
    assert optativas.cargas(texto) == {"5068.1.01": 80, "7696.1.01": 18}
    with pytest.raises(ValueError):
        optativas.cargas("página de outra coisa")
