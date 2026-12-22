import json, pathlib
import pytest
from puc import build

CFG = build.carregar_config(pathlib.Path(__file__).parent.parent / "config")
CFG["ajustes"]["extras_como_optativa"] = ["99002"]
CFG["materias"] = [{"codigo": "9101", "id": "robos", "curto": "Ética dos Robôs", "sigla": "Rob.", "cor": "pink", "padroes": [{"re": "FILOSOFIA:? ETICA"}]},
                   {"codigo": "9102", "id": "conchas", "curto": "Lógica das Conchas", "sigla": "Con.", "cor": "amber", "padroes": [
                       {"re": "LOGICA DAS CONCHAS", "horas": 40}, {"re": "PENSAMENTO DOS MOLUSCOS", "horas": 36, "nota": "Aceita no lugar de Lógica das Conchas"}]}]

def curriculo(**kw):
    base = {"curriculo": "11111", "curso": "Curso Exemplo", "turno": "NOITE", "optativas_feitas": 0, "horas_curso": 3000, "acg_exigidas": 40, "acg_feitas": 0,
            "cursadas": [{"codigo": "1", "sem": "2022/2", "nome": "Acústica I", "nota": 70, "horas": 80}],
            "em_curso": [{"codigo": "99001", "nome": "Optativa Em Curso", "horas": 80}],
            "extras": [{"codigo": "99002", "sem": "2026/1", "nome": "Optativa Extra", "nota": 70, "horas": 80}],
            "a_cursar": [{"codigo": str(9000 + i), "nome": f"Optativa {r}", "horas": 80, "periodo": 2}
                         for i, r in enumerate(["I", "II", "III", "IV"])]
                        + [{"codigo": "9102", "nome": "Filosofia: Lógica das Conchas", "horas": 40, "periodo": 6},
                           {"codigo": "9101", "nome": "Filosofia: Ética dos Robôs", "horas": 80, "periodo": 7}]}
    return {**base, **kw}

SGA = [{"nome": "OPTATIVA EM CURSO", "turma": "9000.1.01", "opt": True, "slots": []},
       {"nome": "ORIGAMI APLICADO", "turma": "9001.1.01", "opt": True, "slots": []},
       {"nome": "FILOSOFIA: ÉTICA DOS ROBÔS", "turma": "5003.1.00", "opt": False, "slots": [["seg", "20:50"]]}]
HUM = [{"nome": "FILOSOFIA: PENSAMENTO DOS MOLUSCOS", "horas": 36, "campus": "São Gabriel", "turno": "NOITE",
        "turma": "5001.1", "curso": "Direito", "slots": [["sex", "19:00"], ["sex", "19:50"]]},
       {"nome": "FILOSOFIA: ÉTICA DOS ROBÔS", "horas": 80, "campus": "Coração Eucarístico", "turno": "NOITE",
        "turma": "5002.1", "curso": "Biblioteconomia", "slots": [["seg", "20:50"], ["seg", "21:40"]]},
       {"nome": "FILOSOFIA: ÉTICA DOS ROBÔS", "horas": 80, "campus": "São Gabriel", "turno": "NOITE",
        "turma": "5003.1", "curso": "Curso Exemplo", "slots": [["seg", "20:50"]]},
       {"nome": "FILOSOFIA: ÉTICA DOS ROBÔS", "horas": 36, "campus": "São Gabriel", "turno": "NOITE",
        "turma": "5004.1", "curso": "Jornalismo", "slots": [["qui", "20:50"]]}]

PERFIL = {"curso": "Curso Exemplo", "campus": "São Gabriel", "turno": "NOITE"}

def montar(perfil=PERFIL, coreu=(), sga=SGA, **kw):
    return build.montar(curriculo(**kw), sga, list(coreu), HUM, CFG, hoje="2026-12-21", perfil=perfil)

def test_optativa_em_curso_e_extra_abatem():
    d = montar()
    assert d["optativasHoras"] == {"total": 320, "feitas": 160, "porVaga": 80}
    assert [o["nome"] for o in d["optativas"]] == ["Origami Aplicado"]

def test_optativas_depois_que_o_sga_credita():
    cur = curriculo()
    d = montar(em_curso=[], a_cursar=cur["a_cursar"][1:], optativas_feitas=80)
    assert d["optativasHoras"]["feitas"] == 160

def test_materias_e_em_curso_conta_como_feita():
    d = montar()
    assert [m["id"] for m in d["materias"]] == ["conchas", "robos"]
    assert any(c["nome"] == "Optativa Em Curso" and c["sem"] == "Em curso" for c in d["cursadas"])

def test_materia_equivalente_atende_e_meia_turma_e_marcada():
    t = {x["turma"]: x for x in montar()["turmas"]}
    assert t["5001.1"]["m"] == "conchas" and "Aceita" in t["5001.1"]["obs"] and t["5001.1"]["etapa"] == 2
    assert t["5002.1"]["meia"] is True
    assert t["5003.1.00"]["etapa"] == 1 and t["5003.1.00"]["meia"] is False
    assert "5003.1" not in t and "5004.1" not in t

def test_materias_do_ajuste_pessoal_valem_e_o_repositorio_nao_traz_nenhuma(tmp_path):
    config = pathlib.Path(__file__).parent.parent / "config"
    (tmp_path / "ajustes.json").write_text(json.dumps({"materias": CFG["materias"]}), encoding="utf-8")
    assert build.carregar_config(config)["materias"] == []
    pessoal = build.carregar_config(config, tmp_path / "ajustes.json")
    assert pessoal["materias"] == CFG["materias"] and "materias" not in pessoal["ajustes"]

def test_materia_fora_da_configuracao():
    d = montar(a_cursar=[{"codigo": "1234", "nome": "Matéria Nova", "horas": 40, "periodo": 1}])
    assert d["materias"][0]["curto"] == "Matéria Nova" and d["materias"][0]["cor"]

def test_curriculo_vazio_levanta():
    with pytest.raises(ValueError):
        montar(cursadas=[], a_cursar=[], em_curso=[])

def test_extracurricular_contada_aparece_como_pendente():
    d = montar()
    assert d["optativasPendentes"] == [{"nome": "Optativa Extra", "horas": 80}]

def test_campus_e_curso_vem_do_perfil():
    d = montar(perfil={"curso": "Direito", "campus": "Betim", "turno": "MANHA"})
    assert d["perfil"]["campus"] == "Betim"
    assert {t["campus"] for t in d["turmas"] if t["etapa"] == 1} == {"Betim"}

def test_optativas_contam_as_ja_creditadas_e_o_tamanho_da_vaga():
    vagas = [{"codigo": "8", "nome": f"Optativa {r}", "horas": 40, "periodo": 1} for r in ("I", "II")]
    d = montar(a_cursar=vagas, em_curso=[], extras=[], optativas_feitas=80)
    assert d["optativasHoras"] == {"total": 160, "feitas": 80, "porVaga": 40}

def test_quem_e_do_coreu_nao_ve_a_propria_turma_duas_vezes():
    aula = {"nome": "Filosofia: Ética dos Robôs", "turma": "5003.1.00-1", "slots": [["seg", "20:50"]]}
    d = montar(perfil={**PERFIL, "campus": "Coração Eucarístico"}, coreu=[aula])
    assert [t["turma"] for t in d["turmas"] if t["turma"].startswith("5003")] == ["5003.1.00"]

def test_nome_com_virtual_no_sga_casa_com_o_curriculo():
    sga = [{"nome": "MATÉRIA NOVA (VIRTUAL)", "turma": "1.1.01", "opt": False, "slots": [["seg", "07:00"]]}]
    d = montar(sga=sga, a_cursar=[{"codigo": "1234", "nome": "Matéria Nova", "horas": 40, "periodo": 1}])
    assert [t["turma"] for t in d["turmas"]] == ["1.1.01"]

def test_primeiro_periodo_monta_sem_disciplinas_cursadas():
    assert montar(cursadas=[])["materias"]

def test_turma_sem_horario_so_entra_se_for_a_unica_da_materia():
    sem = lambda turma, nome: {"nome": nome, "turma": turma, "opt": False, "slots": [], "sem_horario": True}
    sga = SGA + [sem("1.1.01", "FILOSOFIA: ÉTICA DOS ROBÔS"), sem("2.1.01", "PROJETO VIRTUAL")]
    d = montar(sga=sga, a_cursar=curriculo()["a_cursar"] + [{"codigo": "77", "nome": "Projeto Virtual", "horas": 40, "periodo": 1}])
    turmas = {t["turma"]: t for t in d["turmas"]}
    assert "1.1.01" not in turmas and turmas["2.1.01"]["slots"] == []

def test_fora_da_regiao_metropolitana_nao_oferece_outros_campi():
    d = montar(perfil={**PERFIL, "campus": "Poços de Caldas"})
    assert {t["campus"] for t in d["turmas"]} == {"Poços de Caldas"}

def test_optativa_traz_a_carga_da_oferta_pelo_codigo_da_turma():
    sga = SGA + [{"nome": "ORIGAMI APLICADO", "turma": "9002.1.01", "opt": True, "slots": []}]
    d = build.montar(curriculo(), sga, [], HUM, CFG, perfil=PERFIL, cargas={"9001.1.01": 40, "9002.1.01": 80},
                     aluno={"nome": "Fulana Exemplo", "foto": ""})
    assert d["optativas"] == [{"nome": "Origami Aplicado", "horas": 40, "turmas": [{"turma": "9001.1.01", "slots": []}, {"turma": "9002.1.01", "slots": []}]}]
    assert d["aluno"]["nome"] == "Fulana Exemplo"
    assert montar()["optativas"][0]["horas"] is None and montar()["aluno"] is None

def test_extracurricular_ofertada_como_optativa_e_reconhecida_sem_ajuste_manual():
    cfg = {**CFG, "ajustes": {**CFG["ajustes"], "extras_como_optativa": []}}
    sga = SGA + [{"nome": "OPTATIVA EXTRA", "turma": "9003.1.01", "opt": True, "slots": []}]
    assert build.montar(curriculo(), sga, [], HUM, cfg, perfil=PERFIL)["optativasPendentes"] == [{"nome": "Optativa Extra", "horas": 80}]
    assert build.montar(curriculo(), SGA, [], HUM, cfg, perfil=PERFIL)["optativasPendentes"] == []

def test_limite_vem_do_sga_e_o_ajuste_manual_vence():
    assert montar()["limiteHoras"] == build.LIMITE_PADRAO
    assert build.montar(curriculo(), SGA, [], HUM, CFG, perfil=PERFIL, limite=600)["limiteHoras"] == 600
    assert build.montar(curriculo(), SGA, [], HUM, {**CFG, "ajustes": {**CFG["ajustes"], "limite_horas": 500}}, perfil=PERFIL, limite=600)["limiteHoras"] == 500
