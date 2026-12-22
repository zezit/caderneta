import json
import pathlib
import pytest
from puc.integracoes import arquivo
from puc.sync import ErroColeta

BRUTO = json.loads((pathlib.Path(__file__).parent / "amostras/arquivo.json").read_text(encoding="utf-8"))
R = arquivo.montar(BRUTO)
POR_ID = {c["id"]: c for c in R["cursos"]}

def test_do_mais_novo_para_o_mais_antigo():
    assert [c["id"] for c in R["cursos"]] == [201, 206, 202, 205, 207, 204, 203]
    assert [POR_ID[201][k] for k in ("nome", "semestre", "media")] == ["Cálculo Imaginário I", "2025/2", 87.5]
    assert POR_ID[203]["nome"] == "ESPACO-EXEMPLO"

def test_espaco_sem_nota_e_sem_atividade_nao_e_disciplina():
    assert [i for i, c in POR_ID.items() if not c["disciplina"]] == [206, 203]
    assert POR_ID[205]["disciplina"], "atividades fechadas: não dá para afirmar que não existem"

def test_atividades_em_ordem_de_prazo_e_sem_prazo_no_fim():
    a = POR_ID[201]["atividades"]
    assert [x["id"] for x in a] == [11, 14, 15, 12, 13, 16]
    assert a[0] == {"id": 11, "nome": "Prova 1", "quando": "2025-09-15T10:00", "valor": 30, "nota": 24.5, "situacao": "corrigida", "entregas": []}
    assert {x["id"]: x["situacao"] for x in a} == {11: "corrigida", 14: "entregue", 15: "dispensada", 12: "sem_entrega", 13: "nao_entregue", 16: "nao_entregue"}

def test_arquivos_da_aba_e_dos_modulos_sem_repetir():
    a = {x["id"]: x for x in POR_ID[201]["arquivos"]}
    assert sorted(a) == [501, 502, 503, 504, 506]
    assert a[502] == {"id": 502, "nome": "aula-01-limites.pptx", "tamanho": 18874368, "tipo": "Apresentação", "quando": "2025-08-11T09:00", "bloqueado": False}
    assert a[506] == {"id": 506, "nome": "Lista de exercícios.docx", "tamanho": None, "tipo": "Documento", "quando": None, "bloqueado": False}
    assert a[504]["bloqueado"]

def test_aba_fechada_ainda_mostra_o_que_esta_nos_modulos():
    c = POR_ID[202]
    assert c["fechado"] == ["arquivos"] and [(a["id"], a["bloqueado"]) for a in c["arquivos"]] == [(602, True), (601, False)]
    assert POR_ID[205]["fechado"] == ["atividades", "modulos"] and POR_ID[204]["fechado"] == ["atividades", "arquivos", "modulos"]

def test_entregas_ficam_na_atividade_e_no_curso():
    c = POR_ID[202]
    assert [e["id"] for e in c["atividades"][0]["entregas"]] == [901, 902]        # da mais antiga para a mais nova
    assert c["entregues"][0] == {"id": 901, "nome": "projeto-final.zip", "tamanho": 4194304, "tipo": "Compactado", "quando": "2025-06-08T17:00",
                                 "bloqueado": False, "atividade": "Projeto fictício"}
    assert c["total_entregues"] == {"arquivos": 2, "bytes": 9437184}
    assert POR_ID[207]["entregues"] == [] and POR_ID[205]["total_entregues"] == {"arquivos": 0, "bytes": 0}

def test_mesmo_arquivo_fica_so_nas_entregas():
    c = POR_ID[201]
    assert [(e["id"], e["tipo"], e["bloqueado"]) for e in c["entregues"]] == [(505, "Outro", False), (911, "Texto", False), (912, "PDF", True)]
    assert not {e["id"] for e in c["entregues"]} & {a["id"] for a in c["arquivos"]}

def test_mesma_entrega_em_duas_atividades_conta_uma_vez():
    anexo = {"id": 9, "display_name": None, "size": None, "content-type": None, "created_at": None, "locked_for_user": False}
    envio = {"score": None, "excused": None, "workflow_state": "submitted", "submitted_at": None, "attachments": [anexo]}
    at = [{"id": n, "name": f"T{n}", "due_at": None, "points_possible": 1, "submission_types": ["online_upload"], "submission": envio} for n in (2, 1)]
    r = arquivo.montar({"cursos": [{"id": 1, "name": "A", "course_code": "A", "term": None, "media": None, "atividades": at, "arquivos": [], "modulos": []}]})
    assert [(e["atividade"], e["nome"], e["tamanho"]) for e in r["cursos"][0]["entregues"]] == [("T1", "Arquivo 9", None)]
    assert [len(a["entregas"]) for a in r["cursos"][0]["atividades"]] == [1, 0] and r["totais"]["entregues"] == 1

def test_modulos_so_nomes_na_ordem_do_curso():
    assert POR_ID[201]["modulos"] == [{"nome": "Limites", "itens": ["Aula 1", "Sem título", "Lista de exercícios.docx"]}, {"nome": "Integrais", "itens": []}]

def test_totais():
    conhecidos = [a["tamanho"] for c in R["cursos"] for a in c["arquivos"] if a["tamanho"] is not None]
    assert R["totais"] == {"cursos": 7, "arquivos": 9, "bytes": sum(conhecidos), "entregues": 5, "bytes_entregues": 5242880 + 4194304 + 2048 + 4096 + 300}

def test_ordem_nao_depende_da_ordem_da_copia():
    virado = {"cursos": [{**c, **{k: c[k] and c[k][::-1] for k in ("atividades", "arquivos", "modulos")}} for c in BRUTO["cursos"][::-1]]}
    assert arquivo.montar(virado) == R

def anexo(id):
    return {"id": id, "display_name": f"entrega-{id}.pdf", "size": 10, "content-type": "application/pdf", "created_at": "2025-01-01T12:00:00Z", "uuid": "segredo",
            "url": f"https://x/files/{id}?verifier=segredo", "preview_url": "/x?blob=segredo", "locked_for_user": False}

class Falso:
    def __init__(self, cursos): self.cursos, self.lotes = cursos, []
    def lote(self, caminhos):
        self.lotes.append(caminhos := list(caminhos))
        def corpo(c):
            if "enrollment_state" in c: return self.cursos
            if "/2/" in c: return None
            if "assignments" in c:
                return [{"id": 5, "name": "T", "due_at": None, "points_possible": 1, "submission_types": ["none"], "description": "enunciado", "secure_params": "segredo",
                         "submission": {"score": 1, "workflow_state": "graded", "body": "texto entregue", "preview_url": "https://x/?verifier=1", "attachments": [anexo(31)],
                                        "submission_history": [{"attachments": [anexo(30)]}, {"attachments": [anexo(31)]}, {}]}}]
            if "/files" in c:
                return [{"id": 6, "display_name": "a.pdf", "size": 1, "mime_class": "pdf", "created_at": None, "url": "https://x/files/6?verifier=segredo"}]
            if "/items" in c: return [{"id": 9, "position": 1, "title": "Item buscado", "type": "Page", "html_url": "https://x"}]
            return [{"id": 7, "position": 1, "name": "M", "items_url": "https://x", "items": [{"id": 8, "position": 1, "title": "I", "type": "File", "content_id": 6}]},
                    {"id": 77, "position": 2, "name": "Grande"}]
        return {c: corpo(c) for c in caminhos}

def test_coleta_um_lote_por_tipo_e_guarda_so_o_que_usa():
    nota = {"computed_current_score": 80, "computed_final_score": 70, "user_id": 123456}
    c = Falso([{"id": 1, "name": "A", "enrollments": [nota]}, {"id": 2, "name": "B", "enrollments": [{"computed_final_score": 50}]},
               {"id": 3, "access_restricted_by_date": True}])
    b = arquivo.coletar(c)
    assert [len(l) for l in c.lotes] == [1, 2, 2, 2, 1]                   # o último só busca os itens do módulo que veio sem eles
    assert not any("/3/" in p for l in c.lotes for p in l)              # o Canvas já disse que o acesso acabou
    texto = json.dumps(b)
    assert not any(x in texto for x in ("https:", "segredo", "enunciado", "texto entregue", "123456"))
    assert [x["media"] for x in b["cursos"]] == [80, 50, None]
    assert set(b["cursos"][0]["atividades"][0]["submission"]["attachments"][0]) == {"id", "display_name", "size", "content-type", "created_at", "locked_for_user"}
    r = {x["id"]: x for x in arquivo.montar(b)["cursos"]}
    assert [e["id"] for e in r[1]["entregues"]] == [30, 31]              # inclui a versão anterior, sem repetir a atual
    assert r[1]["modulos"][1]["itens"] == ["Item buscado"] and r[3]["nome"] == "Curso 3"
    assert r[2]["fechado"] == r[3]["fechado"] == ["atividades", "arquivos", "modulos"]

def test_sem_a_lista_de_cursos_a_copia_anterior_continua_valendo():
    with pytest.raises(ErroColeta):
        arquivo.coletar(Falso(None))

def test_nada_concluido():
    assert arquivo.montar(arquivo.coletar(Falso([]))) == {"cursos": [], "totais": {"cursos": 0, "arquivos": 0, "bytes": 0, "entregues": 0, "bytes_entregues": 0}}
