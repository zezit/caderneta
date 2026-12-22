import json
import pathlib
import pytest
from puc import app, build, sync
from puc.collect.canvas import Canvas, sigla
from puc.parsers import perfil, sga_turmas

PAGINA = "FULANO DE TAL\nMatrícula: 000000 | Código de Pessoa: 0000000\nCurso Exemplo - CAMPUS SÃO GABRIEL - PSG - NOITE\nNoticia Mensagens Sair"

def test_perfil_guarda_so_a_linha_do_curso():
    assert perfil.extrair(PAGINA) == "Curso Exemplo - CAMPUS SÃO GABRIEL - PSG - NOITE"

@pytest.mark.parametrize("linha, esperado", [
    ("Curso Exemplo - CAMPUS SÃO GABRIEL - PSG - NOITE", ("Curso Exemplo", "São Gabriel", "NOITE")),
    ("Ciências Biológicas - CAMPUS CORAÇÃO EUCARÍSTICO - PMG - MANHÃ", ("Ciências Biológicas", "Coração Eucarístico", "MANHA")),
    ("Direito - CAMPUS POÇOS DE CALDAS - PPC - TARDE", ("Direito", "Poços de Caldas", "TARDE"))])
def test_perfil(linha, esperado):
    r = perfil.parse(linha)
    assert (r["curso"], r["campus"], r["turno"]) == esperado

def test_perfil_ilegivel_levanta():
    with pytest.raises(ValueError):
        perfil.parse("Noticia Mensagens Sair")

def test_aulas_da_manha():
    assert sga_turmas.slots("11231124") == [["seg", "08:50"], ["seg", "09:40"]]

@pytest.mark.parametrize("curso, esperado", [("Ciência da Computação", "CC"), ("Ciências Biológicas", "CB"),
                                             ("Arquitetura e Urbanismo", "AU"), ("Engenharia de Computação", "EC")])
def test_sigla_do_curso(curso, esperado):
    assert sigla(curso) == esperado

def canvas_com(dados, arquivos=()):
    c = Canvas(None, {}, perfil=lambda: dados)
    c._arquivos = [{"display_name": n, "updated_at": "2026", "url": n} for n in arquivos]
    return c

def test_grade_do_coreu_segue_curso_e_turno():
    c = canvas_com({"curso": "Ciência da Computação", "campus": "São Gabriel", "turno": "MANHA"},
                   ["dir-coreu-noite-3.pdf", "cc-coreu-manhã.pdf", "cc-gabriel-manhã-1.pdf"])
    assert c.escolher(c.padrao_coreu())["display_name"] == "cc-coreu-manhã.pdf"

def test_quem_estuda_no_coreu_nao_precisa_da_grade_de_la():
    with pytest.raises(sync.NaoSeAplica):
        canvas_com({"curso": "Direito", "campus": "Coração Eucarístico", "turno": "NOITE"}).padrao_coreu()

def test_espaco_da_coordenacao_e_o_do_curso():
    cursos = [{"id": 1, "name": "Coordenação Ciência da Computação"}, {"id": 2, "name": "Coordenacao de Ciências Biológicas"}]
    assert canvas_com({"curso": "Ciências Biológicas"}).coordenacao(cursos)["id"] == 2
    with pytest.raises(sync.ErroColeta):
        canvas_com({"curso": "Direito"}).coordenacao(cursos)

def test_perfil_atual_usa_sga_depois_curriculo_e_ajuste_manda(tmp_path):
    cur = {"curso": "Curso A", "turno": "NOITE"}
    assert build.perfil_de(None, cur, {}) == {"curso": "Curso A", "campus": "", "turno": "NOITE"}
    sga = {"curso": "Curso A", "campus": "São Gabriel", "turno": "MANHA"}
    assert build.perfil_de(sga, cur, {}) == sga
    assert build.perfil_de(sga, cur, {"campus_proprio": "Betim", "turno": "TARDE"}) == {"curso": "Curso A", "campus": "Betim", "turno": "TARDE"}
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "perfil.txt").write_text("Curso A - CAMPUS SÃO GABRIEL - PSG - NOITE")
    assert app.perfil_atual(tmp_path)["campus"] == "São Gabriel"

def test_fonte_que_nao_se_aplica_nao_e_erro_nem_deixa_copia_velha(tmp_path):
    ler = {f: (lambda c: pathlib.Path(c).read_text()) for f in sync.ARQUIVOS}
    grava = lambda d: d.write_text("v")
    sync.rodar(tmp_path, {"grade_coreu": grava}, lambda b: {}, ler)
    def nao(destino): raise sync.NaoSeAplica("Você já estuda lá")
    st = sync.rodar(tmp_path, {"grade_coreu": nao}, lambda b: {"g": b["grade_coreu"]}, ler)
    assert st["grade_coreu"]["ok"] and st["grade_coreu"]["nao_se_aplica"]
    assert not (tmp_path / "raw" / sync.ARQUIVOS["grade_coreu"]).exists()

def test_quem_estuda_fora_da_regiao_nao_baixa_a_grade_do_coreu():
    with pytest.raises(sync.NaoSeAplica):
        canvas_com({"curso": "Direito", "campus": "Poços de Caldas", "turno": "NOITE"}).padrao_coreu()

def _conta(tmp_path):
    (tmp_path / "raw").mkdir()
    (tmp_path / "perfil").mkdir()
    for nome in ("raw/curriculo.pdf", "dados.json", "status.json", "ajustes.json", "recusa_sga", "recusa_canvas"):
        (tmp_path / nome).write_text("de A")

def test_trocar_de_aluno_guarda_os_dados_antigos_a_parte(tmp_path):
    _conta(tmp_path)
    app.ao_salvar(tmp_path, {"sga_usuario": "B", "sga_senha": "s"}, {"sga"})
    assert not any((tmp_path / n).exists() for n in ("raw", "dados.json", "status.json", "ajustes.json", "perfil", "recusa_sga"))
    assert (tmp_path / "conta-anterior" / "dados.json").read_text() == "de A"
    assert (tmp_path / "conta-anterior" / "raw" / "curriculo.pdf").exists()

def test_digitar_a_senha_libera_nova_tentativa_so_daquele_login(tmp_path):
    _conta(tmp_path)
    app.ao_salvar(tmp_path, {"canvas_senha": "s"}, set())
    assert (tmp_path / "recusa_sga").exists() and not (tmp_path / "recusa_canvas").exists()
    assert (tmp_path / "dados.json").exists()

def test_trocar_a_conta_duas_vezes_nao_apaga_o_que_foi_guardado(tmp_path):
    (tmp_path / "modulos").mkdir()
    (tmp_path / "modulos/faltas.json").write_text("{}")
    (tmp_path / "modulos/hoje.json").write_text("{}")
    (tmp_path / "status.json").write_text(json.dumps({"hoje": {"ok": True}, "faltas": {"ok": True}, "perfil": {"ok": True}}))
    app.ao_salvar(tmp_path, {}, {"canvas"})
    assert set(json.loads((tmp_path / "status.json").read_text())) == {"faltas", "perfil"}
    app.ao_salvar(tmp_path, {}, {"sga"})
    app.ao_salvar(tmp_path, {}, {"sga", "canvas"})
    assert (tmp_path / "modulos-anteriores-sga/modulos/faltas.json").exists() and (tmp_path / "modulos-anteriores-canvas/modulos/hoje.json").exists()
