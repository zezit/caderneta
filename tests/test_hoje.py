import json
import pathlib
from puc.integracoes import hoje

BRUTO = json.loads((pathlib.Path(__file__).parent / "amostras/hoje.json").read_text(encoding="utf-8"))
R = hoje.montar(BRUTO)
POR_ID = {i["id"]: i for i in R["itens"]}

def test_item_completo():
    assert POR_ID["assignment-1"] == {
        "id": "assignment-1", "tipo": "tarefa", "titulo": "Lista 1", "curso": "Cálculo Imaginário", "semestre": "2026/2",
        "quando": "2026-12-22T23:59", "fecha": None, "pontos": 10, "situacao": "pendente", "exige": True, "dispensada": False, "refazer": False,
        "entregue_em": None, "url": "https://pucminas.instructure.com/courses/101/assignments/1"}

def test_mesmo_item_de_duas_fontes_aparece_uma_vez():
    titulos = [i["titulo"] for i in R["itens"]]
    assert len(titulos) == len(set(titulos)) == len(POR_ID)
    assert POR_ID["assignment-2"]["tipo"] == "teste" and POR_ID["assignment-11"]["tipo"] == "forum"      # o planner usa o id do teste e do fórum

def test_situacoes():
    s = {n: POR_ID[f"assignment-{n}"]["situacao"] for n in (3, 4, 5, 6, 7, 10, 12, 20)}
    assert s == {3: "sem_entrega", 4: "corrigida", 5: "pendente", 6: "entregue", 7: "sem_entrega", 10: "sem_entrega", 12: "pendente", 20: "pendente"}
    assert POR_ID["assignment-10"]["dispensada"] and POR_ID["assignment-12"]["refazer"]
    assert POR_ID["assignment-6"]["entregue_em"] == "2026-12-18T17:00"

def test_zero_automatico_nao_e_corrigida():
    s = {n: POR_ID[f"assignment-{n}"]["situacao"] for n in (17, 18, 19, 21)}
    assert s == {17: "nao_entregue", 18: "nao_entregue", 19: "corrigida", 21: "corrigida"}       # as duas últimas são presenciais

def test_zero_automatico_que_so_o_planejador_conta():
    plano = {**BRUTO["planner"][-1], "plannable_id": 20, "submissions": {"submitted": False, "graded": True, "missing": True}}
    for atrasadas in ([], BRUTO["atrasadas"]):
        r = hoje.montar({**BRUTO, "planner": [plano], "atrasadas": atrasadas})
        assert [i["situacao"] for i in r["itens"] if i["id"] == "assignment-20"] == ["nao_entregue"]

def test_so_exige_entrega_quando_o_canvas_diz():
    e = {n: POR_ID[f"assignment-{n}"]["exige"] for n in (3, 5, 13, 30, 31)}
    assert e == {3: False, 5: True, 13: None, 30: None, 31: True}       # 30 só está no planner; 31 também, mas marcado como não entregue

def test_curso_fora_da_lista_vem_do_proprio_item():
    assert [POR_ID["assignment-20"][c] for c in ("curso", "semestre")] == ["Redes Fictícias", "2025/2"]
    assert [POR_ID["assignment-31"][c] for c in ("curso", "semestre")] == ["Oficina Exemplo", "2026/2"]
    assert POR_ID["planner_note-61"]["curso"] is None and POR_ID["planner_note-61"]["url"] == ""

def test_o_que_fica_de_fora_e_contado():
    assert not any("Aviso" in i["titulo"] for i in R["itens"])          # avisos têm tela própria
    assert R["sem_data"] == 1 and "assignment-8" not in POR_ID and POR_ID["assignment-9"]["quando"] is None
    assert R["fechados"] == ["LAB-EXEMPLO"]

def test_ordem_nao_depende_da_ordem_das_fontes():
    virado = {**BRUTO, "planner": BRUTO["planner"][::-1], "atrasadas": BRUTO["atrasadas"][::-1],
              "tarefas": {k: v and v[::-1] for k, v in reversed(BRUTO["tarefas"].items())}}
    assert hoje.montar(virado) == R
    datas = [i["quando"] for i in R["itens"]]
    assert datas == sorted(datas, key=lambda d: (d is None, d or ""))

def test_fontes_fechadas_nao_quebram():
    r = hoje.montar({"cursos": [], "planner": None, "atrasadas": None, "tarefas": {}})
    assert r == {"itens": [], "sem_data": 0, "fechados": ["planejador do Canvas", "lista de atrasadas do Canvas"]}

class Falso:
    def __init__(self): self.pedidos = []
    def cursos(self): return [{"id": 1, "name": "A", "course_code": "A", "term": {"id": 9, "name": "T"}, "teachers": [{"display_name": "X"}],
                             "enrollments": [{"type": "student"}, {"type": "ta"}]}]
    def lote(self, caminhos):
        self.pedidos += (caminhos := list(caminhos))
        tarefa = {"id": 7, "name": "T", "course_id": 1, "due_at": None, "description": "<p>grande</p>", "submission_types": ["none"],
                  "submission": {"workflow_state": "graded", "body": "texto entregue", "score": 3}, "discussion_topic": {"id": 5, "message": "m"}}
        plano = {"plannable_type": "assignment", "plannable_id": 7, "plannable": {"title": "T"},
                 "submissions": {"submitted": True, "feedback": {"comment": "c", "author_name": "n"}}}
        return {c: [plano] if "planner" in c else [tarefa] if "assignments" in c else None for c in caminhos}

def test_coleta_guarda_so_o_que_usa():
    c = Falso()
    b = hoje.coletar(c)
    assert len(c.pedidos) == 3 and c.pedidos[0].startswith("/planner/items?start_date=20")
    texto = json.dumps(b)
    assert not any(x in texto for x in ("grande", "texto entregue", "message", "feedback", "teachers", "score"))
    assert b["atrasadas"] is None and b["tarefas"]["1"][0]["topico"] == 5
    assert hoje.montar(b)["itens"] == []                                # corrigida, sem entrega e sem data: ver sem_data

class Monitor(Falso):
    """Aluno do curso 1 e monitor do 2; o 3 não veio na lista de espaços."""
    def cursos(self):
        return super().cursos() + [{"id": 2, "name": "B", "course_code": "B", "term": None, "enrollments": [{"type": "ta"}]}]
    def lote(self, caminhos):
        self.pedidos += (caminhos := list(caminhos))
        plano = [{"plannable_type": t, "plannable_id": 10 * c + n, "course_id": c, "context_name": "N", "plannable_date": "2026-12-01T12:00:00Z",
                  "plannable": {"title": "T"}, "submissions": t != "calendar_event" and {"submitted": False, "missing": True}}
                 for c in (1, 2, 3) for n, t in enumerate(("assignment", "quiz", "discussion_topic", "calendar_event"))]
        faltando = [{"id": 100 + c, "name": "F", "course_id": c, "due_at": "2026-12-01T12:00:00Z", "submission_types": ["online_upload"], "course": {"id": c, "name": "N"}} for c in (1, 2, 3)]
        return {c: plano if "planner" in c else faltando if "missing" in c else [] for c in caminhos}

def test_espaco_onde_nao_e_aluno_nao_gera_tarefa():
    c = Monitor()
    b = hoje.coletar(c)
    assert not any("/courses/2/" in p for p in c.pedidos) and list(b["tarefas"]) == ["1"]
    ids = {i["id"] for i in hoje.montar(b)["itens"]}
    assert ids == {"assignment-10", "quiz-11", "discussion_topic-12", "calendar_event-13", "calendar_event-23",       # do 2 só fica o evento
                   "assignment-30", "quiz-31", "discussion_topic-32", "calendar_event-33", "assignment-101", "assignment-103"}
