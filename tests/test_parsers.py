"""Fixtures sintéticas: nenhum dado de aluno real."""
import zipfile
import pytest
from puc.collect.sga import relatorio_do_curso
from puc.sync import ErroColeta
from puc.parsers import curriculo, sga_turmas, grade_pdf, humanidades

RELATORIO = """
   Curso: Curso Exemplo                 Turno: MANHÃ
   Curriculo: Curso Exemplo (11111) Data de Conclusão do Provão:
   Carga-horária do Curso: 3000       Carga-horária do Aluno: 100
   Número de Disciplinas Optativas: 1 Carga Horaria Optativa: 60 Número de Créditos Optativos: 4
   Carga Horária Atividade Complementar: 40
   Disciplinas do Curriculo
         10001   MATERIA EQUIVALENTE Cursou Equivalente - 10004 Não
   Ano/Sem. Disciplinas Cursadas/Dispensadas      Nota  Carga Horária Crédito Optativa
   2.020/1 10002 MATERIA ALFA I                   70       80      5     Não
   2.020/1 10003 LABORATÓRIO DE COISAS MUITO 71      80      3     Não
                 (Virtual)
                                                                        Continua
     DATAPUC - Processamento de Dados       1                       01/01/2020
   Disciplinas Equivalentes
   2.020/2 10004 MATERIA BETA                     72       40      2
   Disciplinas Extra-Curriculo
   2.021/1 10005 MATERIA EXTRA (Virtual)          73       80      3
   Disciplinas em Curso
            10006 MATERIA GAMA (Virtual)               80      3      Não
            10007 HISTÓRIA DE ALGUMA COISA E CRIAÇÃO DE 80    5      Não
                 JARDINS
   Disciplinas a Cursar
   Base Bacharel
      Código     Disciplina                              Carga Horária Crédito Período
      10008      OPTATIVA I (Virtual)                      80     5     2
      10009      FUNDAMENTOS DE CANTEIRO E MANEJO DE JARDINEIRAS 40 3    4
   Atividades complementares                                     Carga Horária(H)
      Mínimo de horas exigidas:                                     0040:00
      Total de horas cumpridas:                                     0010:00
"""

def test_curriculo_traz_curso_turno_e_optativas_ja_creditadas():
    c = curriculo.parse(RELATORIO)
    assert (c["curso"], c["turno"], c["optativas_feitas"]) == ("Curso Exemplo", "MANHA", 60)

def test_curriculo_separa_secoes():
    c = curriculo.parse(RELATORIO)
    assert [x["codigo"] for x in c["cursadas"]] == ["10002", "10003", "10004"]
    assert c["cursadas"][0] == {"codigo": "10002", "sem": "2020/1", "nome": "Materia Alfa I", "nota": 70, "horas": 80}
    assert c["cursadas"][1]["nome"] == "Laboratório de Coisas Muito"
    assert [x["nome"] for x in c["em_curso"]] == ["Materia Gama", "História de Alguma Coisa e Criação de Jardins"]
    assert [x["codigo"] for x in c["extras"]] == ["10005"]
    assert c["a_cursar"][1] == {"codigo": "10009", "nome": "Fundamentos de Canteiro e Manejo de Jardineiras", "horas": 40, "periodo": 4}
    assert (c["horas_curso"], c["acg_exigidas"], c["acg_feitas"], c["curriculo"]) == (3000, 40, 10, "11111")

@pytest.mark.parametrize("errado", [
    RELATORIO.replace("80     5     2", "80     5     2    Não"),                    # coluna nova numa linha
    RELATORIO.replace("      10008", "      Cód. 10008").replace("      10009", "      Cód. 10009"),  # nenhuma linha legível
    RELATORIO.replace("80      3      Não\n            10007", "80      3      Talvez\n            10007"),
    RELATORIO.replace("70       80      5     Não", "7,0      80      5     Não"),
])
def test_curriculo_com_linha_ilegivel_levanta(errado):
    assert errado != RELATORIO
    with pytest.raises(ValueError):
        curriculo.parse(errado)

def test_primeiro_periodo_e_ultimo_semestre_sao_lidos():
    primeiro = RELATORIO[:RELATORIO.index("Ano/Sem.")] + RELATORIO[RELATORIO.index("   Disciplinas em Curso"):]
    c = curriculo.parse(primeiro)
    assert c["cursadas"] == [] and c["em_curso"] and c["a_cursar"]
    fim = RELATORIO.index("   Atividades complementares")
    for ultimo in (RELATORIO[:RELATORIO.index("      10008")] + RELATORIO[fim:],
                   RELATORIO[:RELATORIO.index("   Disciplinas a Cursar")] + RELATORIO[fim:]):
        c = curriculo.parse(ultimo)
        assert c["a_cursar"] == [] and c["em_curso"]

def test_com_varias_formacoes_vale_o_relatorio_do_curso_do_cabecalho():
    pedidos = []
    def gerar(opcao):
        pedidos.append(opcao)
        return {"Antigo": "Direito", "Atual": "Ciências Biológicas"}[opcao]
    opcoes = ["Selecione a formação", "Antigo", "Atual"]
    assert relatorio_do_curso(opcoes, gerar, lambda r: r, "Ciências Biológicas") == "Ciências Biológicas"
    with pytest.raises(ErroColeta):
        relatorio_do_curso(opcoes, gerar, lambda r: r, "Medicina")
    assert relatorio_do_curso(opcoes[:2], gerar, lambda r: r, "Medicina") == "Direito"

@pytest.mark.parametrize("texto", ["", "página de login", RELATORIO.replace("Disciplinas a Cursar", "Outra coisa")])
def test_curriculo_sem_secoes_levanta(texto):
    with pytest.raises(ValueError):
        curriculo.parse(texto)

def test_slots_decodifica_noite():
    assert sga_turmas.slots("13411342") == [["qua", "19:00"], ["qua", "19:50"]]
    assert sga_turmas.slots("22652266") == [["sex", "17:10"], ["sex", "18:00"]]

HTML = """<h3 class="smc-sgagrad-agrupamento-periodo">4° Período</h3>
<span class="smc-sgagrad-disciplina">
MATERIA A </span><table><tr><td><span>Turma 5201.1.00 <a href="javascript:insereTurma('5201100')"
onmouseover="mouseOver('5201100','13411342','S')"><img></a></span></td></tr></table>
<span>Turma 5202.1.01 (Aula Síncrona) <a onmouseover="mouseOver('5202101','22612262','S')"></a></span>
Optativas <a href="javascript:mensagemOptativas();">(O que é?)</a><span class="smc-sgagrad-disciplina">OPTATIVA X </span>
<i>(PUC Virtual)</i><span>Turma 9000.1.01 </span>"""

def test_horario_desconhecido_vira_aviso_e_a_turma_fica():
    with pytest.raises(ValueError):
        sga_turmas.slots("131113X9")
    html = """<span class="smc-sgagrad-disciplina">ACUSTICA</span><td>Turma 1234.1.00</td><a onmouseover="mouseOver('1', '1939')">x</a>"""
    t = sga_turmas.parse(html)[0]
    assert t["slots"] == [] and t["sem_horario"] and t["ilegivel"] == "1939"

def test_limite_de_horas_do_quadro_do_sga():
    assert sga_turmas.limite("<span>Carga-Horária máxima permitida: </span><p>750</p> <span>Quantidade Solicitada: </span><p>0</p>") == 750
    assert sga_turmas.limite("750") == 750
    with pytest.raises(ValueError):
        sga_turmas.limite("<p>outra tela</p>")

def test_html_do_plano():
    t = sga_turmas.parse(HTML)
    assert [(x["nome"], x["turma"], x["opt"]) for x in t] == [
        ("MATERIA A", "5201.1.00", False), ("MATERIA A", "5202.1.01", False), ("OPTATIVA X", "9000.1.01", True)]
    assert t[0]["slots"] == [["qua", "19:00"], ["qua", "19:50"]] and t[2]["slots"] == []

def test_html_sem_turmas_levanta():
    with pytest.raises(ValueError):
        sga_turmas.parse("<html><body>Fora do período</body></html>")

def test_celula_com_duas_turmas():
    tabela = [["Período: 5", "", ""], ["Horário", "Segunda", "Sábado"],
              ["19:00\n19:50", "5203.1.00-X-Materiais\nCerâmicos 5204.1.00-8-Topografia Lunar", ""],
              ["13:30", "", "5205.1.01-6-Oficina"]]
    r = {t["turma"]: t for t in grade_pdf.turmas_das_tabelas([tabela])}
    assert r["5203.1.00-X"] == {"turma": "5203.1.00-X", "nome": "Materiais Cerâmicos", "slots": [["seg", "19:00"]]}
    assert r["5205.1.01-6"]["slots"] == [["sab", "13:30"]]

def _xlsx(caminho, linhas):
    textos = []
    def cel(col, n, v):
        if isinstance(v, str):
            textos.append(v); return f'<c r="{col}{n}" t="s"><v>{len(textos)-1}</v></c>'
        return f'<c r="{col}{n}"><v>{v}</v></c>'
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rows = "".join(f'<row r="{n}">' + "".join(cel("ABCDEFGH"[i], n, v) for i, v in enumerate(l)) + "</row>"
                   for n, l in enumerate(linhas, 1))
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{rows}</sheetData></worksheet>")
        z.writestr("xl/sharedStrings.xml", f"<sst {ns}>" + "".join(f"<si><t>{t}</t></si>" for t in textos) + "</sst>")

def test_xlsx_hora_fracionaria(tmp_path):
    cab = ["Turma", "Disciplina", "Curso", "Unidade", "CH", "Turno", "Dia semana", "Horário"]
    _xlsx(tmp_path / "g.xlsx", [cab,
        [5206100.0, "FILOSOFIA X", "Curso Y", "Unidade - PSG", 80.0, "TARDE", "ter", (17*60+10)/1440],
        [5206100.0, "FILOSOFIA X", "Curso Y", "Unidade - PSG", 80.0, "TARDE", "ter", (18*60)/1440]])
    assert humanidades.parse(tmp_path / "g.xlsx") == [{"nome": "FILOSOFIA X", "horas": 80, "campus": "São Gabriel",
        "turno": "TARDE", "turma": "5206.1", "curso": "Curso Y", "slots": [["ter", "17:10"], ["ter", "18:00"]]}]

def test_xlsx_sem_colunas_levanta(tmp_path):
    _xlsx(tmp_path / "g.xlsx", [["Outra", "Coisa"]])
    with pytest.raises(ValueError):
        humanidades.parse(tmp_path / "g.xlsx")
