import copy
import json
import pathlib
import re
import pytest
from puc.integracoes import provas

BRUTO = json.loads((pathlib.Path(__file__).parent / "amostras/provas.json").read_text(encoding="utf-8"))
R = provas.montar(BRUTO)
POR_ID = {e["id"]: e for e in R["eventos"]}

def test_teste_e_tarefa_ligados_sao_um_evento_so():
    assert POR_ID["teste-900"] == {
        "id": "teste-900", "tipo": "teste", "titulo": "Teste de consultas", "curso": "Bancos de Teste", "semestre": "2026/2",
        "inicio": "2026-12-22T19:00", "fim": "2026-12-22T20:40", "diaInteiro": False, "prazo": False, "soFecha": False, "abre": "2026-12-22T19:00", "local": None,
        "valor": 5, "tempoMin": 50, "tentativas": 2, "situacao": "pendente", "url": "https://pucminas.instructure.com/courses/102/assignments/20"}
    assert len(R["eventos"]) == len(POR_ID) and not {"tarefa-20", "tarefa-21", "tarefa-22"} & set(POR_ID)

@pytest.mark.parametrize("lado", ["tarefa", "teste"])
def test_basta_um_dos_lados_para_ligar(lado):
    b = copy.deepcopy(BRUTO)
    if lado == "tarefa":
        for q in b["testes"]["102"]: q["assignment_id"] = None
    else:
        for a in b["tarefas"]["102"]: a["quiz_id"] = None
    assert provas.montar(b) == R

def test_lista_de_testes_fechada_nao_muda_o_id():
    r = provas.montar({**BRUTO, "testes": {**BRUTO["testes"], "102": None}})
    assert {"teste-900", "teste-901"} <= {e["id"] for e in r["eventos"]} and r["fechados"]["testes"] == ["Bancos de Teste", "Cálculo Imaginário"]

@pytest.mark.parametrize("titulo,sim", [
    ("Prova 1", True), ("PROVA_02", True), ("prova2 - turma B", True), ("1ª Avaliação", True), ("Avaliações parciais", True), ("Exame Especial", True),
    ("Teste Global", True), ("Reavaliação", True), ("Teste 3", False), ("Aprovação do tema", False), ("Comprovante", False), ("Autoavaliação", False),
    ("Auto-avaliação", False), ("Prova de conceito", False), ("Avaliação heurística", False), ("Revisão para a prova", False), ("Gabarito da Prova 1", False),
    ("Lista de exercícios para a prova", False), ("Avaliação por pares", False), ("", False), (None, False)])
def test_regra_de_prova(titulo, sim):
    assert provas.eh_prova(titulo) is sim

def test_tipos():
    assert {n: POR_ID[n]["tipo"] for n in ("tarefa-1", "tarefa-2", "tarefa-4", "teste-901", "teste-902", "teste-903", "evento-50")} == {
        "tarefa-1": "entrega", "tarefa-2": "prova", "tarefa-4": "entrega", "teste-901": "prova",
        "teste-902": "entrega",                                              # pesquisa de opinião nunca é prova
        "teste-903": "teste", "evento-50": "evento"}

def test_horarios():
    assert [POR_ID["teste-901"][c] for c in ("inicio", "fim", "abre")] == ["2026-12-29T10:00", None, "2026-12-20T00:00"]   # aberto por dias: vale o prazo
    assert [POR_ID["tarefa-3"][c] for c in ("inicio", "diaInteiro")] == ["2026-12-28", True]      # presencial às 23:59 é data sem horário
    assert [POR_ID["tarefa-2"][c] for c in ("inicio", "diaInteiro")] == ["2026-12-18T19:00", False]
    assert [POR_ID["tarefa-1"][c] for c in ("inicio", "diaInteiro")] == ["2026-12-22T23:59", False]
    assert {n: POR_ID[n]["prazo"] for n in ("tarefa-1", "tarefa-2", "tarefa-3", "teste-900", "teste-901", "evento-50", "evento-60")} == {
        "tarefa-1": True, "teste-901": True, "tarefa-2": False,              # prova presencial: o Canvas não diz se é início ou fim
        "tarefa-3": False, "teste-900": False, "evento-50": False, "evento-60": False}
    assert [POR_ID["tarefa-6"][c] for c in ("inicio", "soFecha")] == ["2027-01-08T23:59", True]

def test_situacoes():
    assert {n: POR_ID[n]["situacao"] for n in ("tarefa-1", "tarefa-2", "tarefa-4", "tarefa-23", "tarefa-24", "tarefa-25", "teste-902", "teste-903", "evento-50")} == {
        "tarefa-1": "pendente", "tarefa-2": "sem_entrega", "tarefa-4": "corrigida", "tarefa-23": None, "tarefa-24": "dispensada",
        "tarefa-25": "pendente", "teste-902": "entregue", "teste-903": None, "evento-50": None}

def test_eventos_do_calendario():
    assert [POR_ID["evento-50"][c] for c in ("curso", "inicio", "fim", "local")] == ["Cálculo Imaginário", "2026-12-17T18:00", "2026-12-17T19:40", "Prédio 3, sala 201"]
    assert [POR_ID["evento-53"][c] for c in ("curso", "inicio", "fim", "diaInteiro")] == ["Bancos de Teste", "2026-12-15", None, True]
    assert [POR_ID["evento-60"][c] for c in ("curso", "inicio", "fim")] == [None, "2027-02-10T14:00", None]
    assert "evento-52" not in POR_ID                                         # o Canvas esconde o evento que foi dividido por turma

def test_o_que_fica_de_fora_e_contado():
    assert R["semData"] == {"prova": 1, "teste": 0, "entrega": 1, "evento": 1}
    assert R["fechados"] == {"tarefas": ["LAB-EXEMPLO"], "testes": ["Cálculo Imaginário"], "eventos": True}

def test_ordem_nao_depende_da_ordem_das_fontes():
    virado = {"cursos": BRUTO["cursos"][::-1], "eventos": [x and x[::-1] for x in BRUTO["eventos"][::-1]],
              **{c: {k: v and v[::-1] for k, v in reversed(BRUTO[c].items())} for c in ("tarefas", "testes")}}
    assert provas.montar(virado) == R
    assert [e["inicio"] for e in R["eventos"]] == sorted(e["inicio"] for e in R["eventos"])

def test_sem_nada():
    assert provas.montar({"cursos": [], "tarefas": {}, "testes": {}, "eventos": [[]]})["eventos"] == []

class Falso:
    def __init__(self, n): self.n, self.pedidos = n, []
    def cursos(self): return [{"id": i, "name": f"C{i}", "course_code": "A", "term": {"id": 9, "name": "T"}, "teachers": [{"display_name": "X"}]} for i in range(1, self.n + 1)]
    def lote(self, caminhos):
        self.pedidos += (caminhos := list(caminhos))
        corpo = {"quizzes": [{"id": 9, "title": "Q", "description": "<p>grande</p>", "permissions": {}}],
                 "assignments": [{"id": 7, "name": "T", "description": "<p>grande</p>", "rubric": [], "submission": {"workflow_state": "graded", "body": "texto entregue", "score": 3}}],
                 "calendar_events": [{"id": 5, "title": "E", "description": "<p>grande</p>", "user": {"name": "N"}}]}
        return {c: next(v for k, v in corpo.items() if k in c.split("?")[0]) for c in caminhos}

def test_coleta_so_pede_listas_e_guarda_so_o_que_usa():
    canvas = Falso(12)
    bruto = provas.coletar(canvas)
    assert all(re.fullmatch(r"/(courses/\d+/(quizzes|assignments)|calendar_events)\?\S+", c) for c in canvas.pedidos)      # nunca abre uma tentativa
    eventos = [c for c in canvas.pedidos if c.startswith("/calendar_events")]
    assert [c.count("context_codes[]=course_") for c in eventos] == [0, 10, 2]          # o Canvas ignora o que passa de dez; sem código é o próprio usuário
    texto = json.dumps(bruto)
    assert not any(x in texto for x in ("grande", "texto entregue", "score", "display_name", "permissions", "rubric", '"user"'))
    assert provas.montar(json.loads(texto))["semData"] == {"prova": 0, "teste": 1, "entrega": 1, "evento": 1}
