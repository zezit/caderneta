import json
import pathlib
import pytest
from puc.integracoes import notas

BRUTO = json.loads((pathlib.Path(__file__).parent / "amostras/notas.json").read_text(encoding="utf-8"))

@pytest.fixture
def r():
    return notas.montar(BRUTO)

def curso(r, id):
    return next(c for c in r["cursos"] if c["id"] == id)

def atividade(r, id):
    return next(a for c in r["cursos"] for a in c["atividades"] if a["id"] == id)

def test_cursos_em_ordem_e_os_que_ficam_fora_sao_contados(r):
    assert [(c["semestre"], c["nome"]) for c in r["cursos"]] == [
        ("2026/2", "Matéria Inventada A"), ("2026/2", "Matéria Inventada B"), ("2026/2", "Matéria Inventada D"),
        ("2026/1", "Matéria Inventada C")]
    assert r["semAtividade"] == ["Espaço de Avisos"] and r["fechados"] == ["Matéria Fechada"]
    assert curso(r, 101)["professores"] == ["Professor Exemplo Dois", "Professora Exemplo Um"]
    assert curso(r, 101)["media"] == 78.95 and curso(r, 103)["media"] is None

def test_situacoes(r):
    assert {i: atividade(r, i)["situacao"] for i in (1001, 1003, 1005, 1006, 1009, 2004)} == {
        1001: "avaliada", 1003: "em_correcao", 1005: "sem_nota", 1006: "dispensada", 1009: "nao_vale", 2004: "nao_entregue"}

def test_nota_nula_nao_e_zero(r):
    assert atividade(r, 1005)["nota"] is None and atividade(r, 2003)["nota"] == 0
    assert atividade(r, 1003)["nota"] is None and atividade(r, 1003)["parcial"] == 3

def test_pontos_so_do_que_conta(r):
    # fora: dispensada, a que não entra na nota final e a que não vale nota
    assert curso(r, 101)["pontos"] == {"distribuidos": 100, "obtidos": 44.5, "semNota": 45}
    assert [a["id"] for a in curso(r, 101)["atividades"] if not a["conta"]] == [1007, 1006, 1009]

def test_diz_qual_o_professor_tirou_da_nota_final(r):
    assert [a["id"] for a in curso(r, 101)["atividades"] if a["omitida"]] == [1007]

def test_peso_so_quando_o_curso_usa(r):
    assert [(g["nome"], g["peso"]) for g in curso(r, 101)["grupos"]] == [("Provas", None), ("Trabalhos", None)]
    b = curso(r, 102)
    assert b["comPesos"] and [(g["nome"], g["peso"], g["descarta"]) for g in b["grupos"]] == [("Provas", 60, 0), ("Listas de exercícios", 40, 1)]
    assert b["grupos"][0]["pontos"] == {"distribuidos": 20, "obtidos": 6, "semNota": 10}

def test_conceito_so_nos_tipos_que_usam(r):
    assert [atividade(r, i)["conceito"] for i in (1001, 1008, 2001)] == [None, "complete", "C"]

def test_entrega_atraso_e_datas_locais(r):
    a = atividade(r, 1002)
    assert (a["quando"], a["entregueEm"], a["atraso"]) == ("2026-10-15T23:59", "2026-10-17T02:30", 1590)
    assert [x["id"] for x in curso(r, 101)["atividades"]][-2:] == [1005, 1009], "sem prazo vai para o fim"

def test_comentarios_em_ordem_e_com_quem_escreveu(r):
    c = atividade(r, 1002)["comentarios"]
    assert [(x["quando"], x["meu"], x["anexos"]) for x in c] == [("2026-10-19T15:30", False, ["correcao.pdf"]), ("2026-10-20T09:00", True, [])]
    assert c[0]["autor"] == "Professora Exemplo Um" and "<b>citar</b>" in c[0]["texto"]

def test_entregas_fechadas_usam_a_da_atividade_e_avisam(r):
    c = curso(r, 103)
    assert c["semComentarios"] and not curso(r, 101)["semComentarios"]
    assert c["atividades"][0]["nota"] == 22 and c["grupos"][0]["nome"] == "Sem grupo"

def test_entrega_nula():
    b = json.loads(json.dumps(BRUTO))
    b["entregas"]["101"] = []
    a = notas.montar(b)["cursos"][0]
    assert {x["nota"] for x in a["atividades"]} == {None} and a["pontos"]["obtidos"] == 0

def test_coletar_guarda_so_o_que_usa():
    pedidos = []
    class Canvas:
        def cursos(self):
            return [{"id": 1, "name": "A", "uuid": "x", "enrollments": [{"type": "student", "computed_current_score": 9, "user_id": 7}]},
                    {"id": 2, "name": "Monitoria", "enrollments": [{"type": "ta"}]}]
        def lote(self, caminhos):
            pedidos.extend(caminhos)
            return {c: None if "submissions" in c else [{"id": 5, "description": "<p>longo</p>", "submission": {"body": "texto", "score": 1}}]
                    for c in pedidos}
    b = notas.coletar(Canvas())
    assert pedidos == ["/courses/1/assignment_groups?per_page=100", "/courses/1/assignments?include[]=submission&per_page=100",
                       "/courses/1/students/submissions?student_ids[]=self&include[]=submission_comments&per_page=100"]
    texto = json.dumps(b)
    assert not any(x in texto for x in ("uuid", "longo", "body", "Monitoria")) and b["entregas"] == {"1": None}
    assert notas.montar(b)["cursos"][0]["pontos"]["obtidos"] == 1

@pytest.mark.parametrize("nome, fora", [("Reavaliação", True), ("REAVALIAÇÃO 2026/2", True), ("Atividade Repositiva", False), ("Trabalho de reavaliação de código", False)])
def test_reavaliacao_fica_fora_da_soma(nome, fora):
    b = json.loads(json.dumps(BRUTO))
    antes = notas.montar(b)["cursos"][0]
    i = str(antes["id"])
    b["atividades"][i].append({"id": 999001, "name": nome, "assignment_group_id": None, "points_possible": 30, "due_at": None,
                               "grading_type": "points", "omit_from_final_grade": False, "html_url": None,
                               "submission": {"assignment_id": 999001, "score": 20, "workflow_state": "graded"}})
    depois = notas.montar(b)["cursos"][0]
    nova = next(a for a in depois["atividades"] if a["id"] == 999001)
    assert (nova["reavaliacao"], nova["conta"], nova["nota"]) == (fora, not fora, 20)
    assert depois["pontos"]["distribuidos"] - antes["pontos"]["distribuidos"] == (0 if fora else 30)
