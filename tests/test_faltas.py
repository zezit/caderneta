"""Faltas do SGA, com HTML inventado no formato das páginas reais."""
import json
import pathlib
import pytest
from puc.comum import normalizar
from puc.integracoes import faltas
from puc.parsers import nota_frequencia as nf

def linha(data, nome, valor, nota, atualizada="", total=False):
    classe = ' class="smc-grid-totalizador"' if total else ""
    quando = f"Nota atualizada em: {atualizada} " if atualizada else " "
    celulas = [f"<span> {data}   \n\t</span>", f"<p> \n<span> {nome}   </span>\n</p>", f"<p> \n<span>\n{valor}</span>\n</p>",
               f"<p> \n<span>\n\t{nota} \n</span></p>"]
    return "<tr> \n" + "".join(f'<td{classe} nowrap="" valign="TOP">{c}</td> \n' for c in celulas) + f"<td><span>\n{quando}</span></td></tr> \n"

def nota(n, pct):
    return f"{n} \n\t&nbsp;( {pct} % ) "

def disciplina(nome, turma, aulas, n, pct, link, linhas=""):
    href = f'javascript:abreFaltas({link}, &quot;700001&quot;)' if link else "javascript:msgSemFaltas(&quot;700001&quot;)"
    return f"""<table class="smc-sgagrad-agrupamento-primario" border="0" width="100%">
<tbody><tr> <td valign="TOP"><p>
{nome} - {turma}</p></td> <td><p>
{aulas}
aula(s)
</p></td> <td><p>
{n}
&nbsp; <a id="Link_700001" href="{href}">falta(s)</a>
 ( {pct} % )
</p></td> <td><p>
</p></td> </tr> </tbody></table>
<table class="smc-grid" cellspacing="0"><tbody><tr> <td>Data </td> <td>Atividade </td> <td>Valor </td> <td>Nota </td> <td>Data Atualização </td> </tr>{linhas}</tbody></table>
"""

def pagina(corpo, menu=""):
    return f"""<html><body><p>Aluno: FULANA DE TAL EXEMPLO - 000111</p><input type="hidden" name="codPessoa" value="424242">
<table><tbody><tr><td><div class="sidenav"><h3>Minhas Disciplinas</h3>{menu}</div></td><td><h3>Disciplinas em Curso</h3></td></tr>
<tr><td><p><span>{corpo}</span></p></td></tr></tbody></table><footer>Rodapé</footer></body></html>"""

def falta(aulas, n, situacao, data, hora, pedido="", obs=""):
    return f"""<tr><td><p><table border="0" class="smc-sgagrad-grid-linha"><tbody><tr>
<td><p><font><span>{aulas}
</span></font></p></td><td><p>{n}
</p></td><td><p>
</p><p>{situacao}                      </p></td><td><p>{data}
</p></td><td><p>{hora}
</p></td><td><p>{pedido}        </p></td><td><p></p></td></tr>
<tr><td colspan="7"><p></p><div id="divOBS_1" style="display:none;"><b>Observação: </b>{obs}</div></td></tr></tbody></table></p></td></tr>"""

def popup(*linhas):
    return f"""<html><body><p>FULANA DE TAL EXEMPLO</p><table><tbody><tr><td><p><table border="0"><tbody><tr>
<td><p>Nº de Aulas</p></td><td><p>Nº de Faltas</p></td><td><p>Situação</p></td><td><p>Data da Aula</p></td><td><p>Hora</p></td><td><p>Pedido</p></td><td></td>
</tr></tbody></table></p></td></tr>{''.join(linhas)}</tbody></table>
<table class="smc-sgagrad-legenda"><tbody><tr><td>Legenda</td></tr></tbody></table></body></html>"""

ATIVIDADES = (linha("10/09/2026", "Prova A", "30.00", nota("21.50", 72), "12/09/2026  08:15:00")
              + linha("01/09/2026", "Lista A &amp; B", "10.00", nota("0.00", 0), "02/09/2026  23:59:59")
              + linha("20/11/2026", "Prova B", "40.00", "&nbsp;(  -  % )"))
SOMATORIO = linha("31/12/2026", "Somatório das Avaliações\n", "80.00", nota("21.50", 27), total=True)
BLOCO = disciplina("OFICINA DE MAPAS II", "1234.1.02", 80, 4, "5.00", "55, 2026, 2", ATIVIDADES + SOMATORIO)
DATAS = popup(falta(2, 2, "Ausente", "15/09/2026", "19:00"), falta(2, 2, "Ausente", "08/09/2026", "20:50", "Deferido"))

class SGA:
    def __init__(self, *paginas): self.fila, self.pedidos = list(paginas), []
    def html(self, caminho):
        self.pedidos.append(caminho)
        return self.fila.pop(0)

def montado(corpo, popups=()):
    return faltas.montar(faltas.coletar(SGA(pagina(corpo), *popups)))["disciplinas"]

def test_disciplina_completa():
    [d] = montado(BLOCO, [DATAS])
    assert (d["nome"], d["turma"], d["ano"], d["semestre"]) == ("Oficina de Mapas II", "1234.1.02", 2026, 2)
    assert (d["aulas"], d["faltas"], d["percentual"], d["avisos"]) == (80, 4, 5.0, [])
    assert set(d) == {"nome", "turma", "ano", "semestre", "aulas", "faltas", "percentual", "datas", "avisos"}
    assert d["datas"] == [
        {"data": "2026-09-08", "hora": "20:50", "aulas": 2, "faltas": 2, "situacao": "Ausente", "pedido": "Deferido"},
        {"data": "2026-09-15", "hora": "19:00", "aulas": 2, "faltas": 2, "situacao": "Ausente", "pedido": None}]

def test_coleta_so_o_necessario_e_sem_dados_da_pessoa():
    sem = disciplina("AULA VAZIA", "1234.1.03", 40, 0, "0.00", None)
    sga = SGA(pagina(BLOCO + sem), DATAS)
    bruto = faltas.coletar(sga)
    assert sga.pedidos == ["/sgaaluno4/SilverStream/Pages/pgAln_NotaFrequencia2.html",
                           "/sgaaluno4/SilverStream/Pages/pgAln_Faltas.html?prSeqTurma=55&prAno=2026&prSem=2"]
    assert not any(t in json.dumps(bruto, ensure_ascii=False) for t in ("FULANA", "000111", "424242", "Rodapé", "Legenda", "Prova A", "21.50", "Somatório"))
    vazia = next(d for d in faltas.montar(bruto)["disciplinas"] if d["faltas"] == 0)
    assert vazia["datas"] == vazia["avisos"] == [] and vazia["ano"] is None

def test_primeira_visita_incompleta_repete_uma_vez():
    sga = SGA("<html><body>carregando</body></html>", pagina(BLOCO), DATAS)
    assert len(faltas.montar(faltas.coletar(sga))["disciplinas"]) == 1 and len(sga.pedidos) == 3
    sga = SGA(*["<html><body>outra página</body></html>"] * 3)
    with pytest.raises(ValueError, match="mudou ou não abriu"):
        faltas.coletar(sga)
    assert len(sga.pedidos) == 2

def test_ferias_so_vale_na_pagina_certa():
    assert faltas.montar(faltas.coletar(SGA(pagina(""), pagina("")))) == {"disciplinas": []}
    with pytest.raises(ValueError):
        faltas.montar({"pagina": "", "faltas": {}})
    menu = '<div class="TurmaSGA"><span>OFICINA DE MAPAS II - 700001</span></div>'
    with pytest.raises(ValueError, match="incompleta"):        # o menu lista disciplinas: a página não terminou de abrir
        faltas.coletar(SGA(pagina("", menu), pagina("", menu)))

def test_divergencias_viram_aviso():
    [d] = montado(disciplina("X", "1234.1.02", 80, 5, "9.00", "55, 2026, 2", ATIVIDADES), [DATAS])
    texto = " ".join(d["avisos"])
    assert len(d["avisos"]) == 2 and all(t in texto for t in ("somam 4", "são 5", "9,00%", "6,25%"))

def test_mudanca_na_tabela_de_notas_nao_atrapalha():
    estranha = BLOCO.replace("30.00", "trinta").replace(">Valor ", ">Peso ")
    assert montado(estranha, [DATAS]) == montado(BLOCO, [DATAS])

def test_copia_antiga_com_notas_continua_valendo():
    antiga = {"pagina": BLOCO, "faltas": {"55-2026-2": nf.recortar_faltas(DATAS)}}
    assert faltas.montar(antiga)["disciplinas"] == montado(BLOCO, [DATAS])

def test_faltas_sem_link_para_as_datas():
    [d] = montado(disciplina("X", "1234.1.02", 80, 4, "5.00", None))
    assert d["faltas"] == 4 and d["datas"] == [] and "não abriu a lista" in d["avisos"][0]

@pytest.mark.parametrize("de,para,mensagem", [
    ("aula(s)", "encontros", "aulas"), ("5.00 %", "5,00 %", "faltas"), ("1234.1.02", "T2", "turma"), ("abreFaltas", "verFaltas", "link")])
def test_formato_inesperado_e_erro(de, para, mensagem):
    assert de in BLOCO
    with pytest.raises(ValueError, match=mensagem):
        montado(BLOCO.replace(de, para, 1), [pagina(BLOCO.replace(de, para, 1))])       # as duas visitas vêm iguais

@pytest.mark.parametrize("ruim", ["<html>erro</html>", DATAS.replace("Pedido", "Outro"), DATAS.replace("15/09/2026", "15-09-2026"), DATAS.replace("19:00", "25:00")])
def test_lista_de_datas_inesperada_e_erro(ruim):
    with pytest.raises(ValueError):
        montado(BLOCO, [ruim])

def test_observacao_da_falta_nao_e_guardada():
    bruto = faltas.coletar(SGA(pagina(BLOCO), popup(falta(4, 4, "Ausente", "15/09/2026", "19:00", obs="motivo particular"))))
    assert "motivo particular" not in json.dumps(bruto) and faltas.montar(bruto)["disciplinas"][0]["avisos"] == []

def test_amostra_cobre_os_casos_da_tela():
    amostra = json.loads((pathlib.Path(__file__).parent / "amostras/faltas.json").read_text(encoding="utf-8"))
    ds = faltas.montar(amostra)["disciplinas"]
    assert [d["nome"] for d in ds] == sorted((d["nome"] for d in ds), key=normalizar) and len(ds) >= 6
    assert any(d["avisos"] for d in ds) and any(not d["faltas"] for d in ds) and any(d["faltas"] * 4 > d["aulas"] for d in ds)
