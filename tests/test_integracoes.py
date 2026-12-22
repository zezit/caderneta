"""Regras que valem para toda integração em puc/integracoes. Cada uma traz uma amostra inventada em tests/amostras."""
import json
import os
import pathlib
import re
import subprocess
import sys
import pytest
from puc import integracoes, modulos, sync, texto

RAIZ = pathlib.Path(__file__).parent.parent
TODAS = integracoes.todas()

def amostra(nome):
    return json.loads((RAIZ / "tests/amostras" / f"{nome}.json").read_text(encoding="utf-8"))

@pytest.mark.parametrize("nome", TODAS)
def test_contrato(nome):
    m = TODAS[nome]
    assert m.SISTEMA in ("canvas", "sga") and m.TITULO and m.ORIGEM
    assert m.montar(amostra(nome))[m.LISTA], "a amostra precisa ter ao menos um item"
    antes = json.dumps(amostra(nome), sort_keys=True)
    bruto = json.loads(antes)
    json.dumps(m.montar(bruto))
    assert json.dumps(bruto, sort_keys=True) == antes, "montar não pode alterar a cópia bruta"

@pytest.mark.parametrize("nome", TODAS)
def test_mesma_copia_mesmo_resultado(nome):
    codigo = ("import json,sys;from puc import integracoes;"
              f"print(json.dumps(integracoes.todas()['{nome}'].montar(json.load(open('tests/amostras/{nome}.json', encoding='utf-8')))))")
    a, b = (subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env={**os.environ, "PYTHONHASHSEED": s},
                           capture_output=True, text=True, check=True).stdout for s in ("1", "2"))
    assert a == b

@pytest.mark.parametrize("nome", TODAS)
def test_so_le_e_nao_usa_relogio_ao_montar(nome):
    fonte = pathlib.Path(TODAS[nome].__file__).read_text(encoding="utf-8")
    assert not re.search(r"\.(post|put|delete|patch|click|fill|press|check)\(|method\s*[:=]", fonte)
    assert not re.search(r"\b(now|today|time)\(", fonte.split("def montar(", 1)[1])
    if "/conversations/" in fonte:
        assert "auto_mark_as_read=false" in fonte

class M:
    SISTEMA, TITULO, ORIGEM, LISTA = "canvas", "T", "O", "itens"
    def __init__(self, coletar): self.coletar = coletar
    def montar(self, bruto): return {"n": len(bruto), "itens": bruto}

def test_a_que_falha_mantem_a_copia_e_nao_para_as_outras(tmp_path):
    def quebra(c): raise sync.ErroColeta("fora do ar")
    modulos.atualizar(tmp_path, {"canvas": None}, lista={"a": M(lambda c: [1, 2])})
    st = modulos.atualizar(tmp_path, {"canvas": None}, lista={"a": M(quebra), "b": M(lambda c: [1])})
    assert json.loads((tmp_path / "modulos/a.json").read_text()) == {"n": 2, "itens": [1, 2]}
    assert not st["a"]["ok"] and st["a"]["quando"] and st["a"]["mensagem"] == "fora do ar" and st["b"]["ok"]

def test_leitura_vazia_nao_apaga_a_copia_com_itens(tmp_path):
    rodar = lambda itens: modulos.atualizar(tmp_path, {"canvas": None}, lista={"a": M(lambda c: itens)})["a"]
    rodar([1, 2])
    (tmp_path / "status.json").write_text(json.dumps({"a": {"ok": True, "quando": "01/11/2026 08:00", "mensagem": ""}}))
    st = rodar([])
    assert st["ok"] and st["mantida"] and st["quando"] == "01/11/2026 08:00" and "vazi" in st["mensagem"]
    assert json.loads((tmp_path / "modulos/a.json").read_text())["n"] == 2 == len(json.loads((tmp_path / "brutos/a.json").read_text()))
    st = rodar([3])
    assert "mantida" not in st and json.loads((tmp_path / "modulos/a.json").read_text())["n"] == 1

def test_primeira_leitura_vazia_vale(tmp_path):
    assert "mantida" not in modulos.atualizar(tmp_path, {"canvas": None}, lista={"a": M(lambda c: [])})["a"]

def test_so_roda_o_sistema_pedido(tmp_path):
    assert modulos.atualizar(tmp_path, {"sga": None}, lista={"a": M(lambda c: [])}) == {}

def test_textos():
    assert texto.data_local("2026-12-22T02:59:59Z") == "2026-12-21T23:59" and texto.data_local(None) is None
    assert texto.sem_html("<p>Oi,&nbsp;<b>turma</b></p><script>x()</script><p>Até</p>") == "Oi, turma\nAté"
    assert texto.sem_html("<b>quarta</b>, sala <a href='x'>1</a>.") == "quarta, sala 1."
    assert texto.sem_html("<tr><td>P1</td><td>20</td></tr>") == "P1 20"
    assert texto.curso({"id": 1, "name": "\u2800 ", "course_code": "ABC"})["nome"] == "ABC"
    assert texto.curso({"id": 2, "name": "Acústica I - Campus X - 2026/2", "term": {"name": "Graduação - 2026/2"}}) == {
        "id": 2, "nome": "Acústica I", "completo": "Acústica I - Campus X - 2026/2", "semestre": "2026/2"}
