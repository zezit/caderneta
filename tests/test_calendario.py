import pytest
from puc import datas
from puc.parsers import calendario

PDF = """Calendário Acadêmico e Administrativo
Para o 1º semestre 2027 Para o 2º semestre 2027
Início das aulas – calouros e veteranos 11/2/2027 2/8/2027
Término das aulas veteranos – 18 semanas 30/6/2027 14/12/2027
Término das aulas veteranos – 20 semanas 14/7/2027 22/12/2027
Dispensa de disciplina Entrada do pedido Até 20 dias após o início das aulas.
Matrícula de estudantes veteranos Solicitação do Plano de Estudo De 7/12/2026 a 5/1/2027 De 21/6 a 15/7/2027
Formaturas Requerimento de formatura De 15/3 a 16/4/2027 De 15/9 a 15/10/2027
Período de realização das Colações de Grau De 29/7 a 23/8/2027 De 27/1 a 18/2/2028"""
PAGINA = """<p>O período de matrícula para o <b>1° semestre de 2027</b> inicia-se</p><li>1ª Etapa - 07/12/2026 a 05/01/2027 - Solicitação do plano de estudos pela <em>Web</em></li>
<li>3ª Etapa - 13/01/2027 a 10/03/2027 - Matrícula fora do prazo ou alteração de matrícula pela Web</li>"""

def test_calendario_oficial_vira_as_datas_do_app():
    d = datas.montar(calendario.academico(PDF), calendario.matricula(PAGINA), "2026-12-21")
    assert d["semestres"] == ["2027/1", "2027/2"] and d["formatura"] == ["agosto de 2027", "dezembro de 2027"]
    assert d["plano_fim"] == "2027-01-05" and d["alteracao_inicio"] == "13/01" and d["aviso"] == ""
    assert d["eventos"] == [["07/12 a 05/01", "Solicitação do plano de estudos"], ["13/01 a 10/03", "Alteração"], ["11/02", "Começam as aulas"],
                            ["até 03/03", "Pedido de dispensa de disciplina"], ["15/03 a 16/04", "Requerimento de formatura"],
                            ["14/07", "Terminam as aulas"], ["29/07 a 23/08", "Colações de grau"]]

def test_periodo_que_vira_o_ano():
    assert calendario.periodo("20/12", "10/1/2027") == ["2026-12-20", "2027-01-10"]

def test_linha_que_mudou_e_erro_e_nao_palpite():
    for ruim in (PDF.replace("11/2/2027 2/8/2027", "11/2/2027"), PDF.replace("Requerimento de formatura", "Pedido"), "outro pdf"):
        with pytest.raises(ValueError):
            calendario.academico(ruim)
    with pytest.raises(ValueError):
        calendario.matricula("<p>Em breve</p>")

def test_sem_calendario_as_datas_ficam_nulas():
    d = datas.montar(None, None, "2027-05-02")
    assert d["semestres"] == ["2027/2", "2028/1"] and d["plano_fim"] is None and d["alteracao_inicio"] is None and d["eventos"] == []

def test_divergencia_entre_as_fontes_vira_aviso():
    outra = PAGINA.replace("05/01/2027", "08/01/2027")
    assert "confirmar" in datas.montar(calendario.academico(PDF), calendario.matricula(outra), "2026-12-21")["aviso"]
