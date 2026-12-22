"""Leitura do SGA. Só navega e lê: nunca clica em confirmar, enviar ou aceitar."""
import io
from ..comum import normalizar
from ..contas import impressao
from ..parsers import curriculo as relatorio, perfil as cabecalho, sga_turmas as relacao
from ..sync import ErroColeta

BASE = "https://www.sistemas.pucminas.br"
DEFINICAO = f"{BASE}/sga4/SilverStream/Pages/pgAln_DefCurricular.html"

def relatorio_do_curso(opcoes, gerar, curso_de, curso):
    """Com mais de uma formação na conta, só serve o relatório do curso que o cabeçalho mostra."""
    reais = [o for o in opcoes if o.strip() and not o.strip().startswith("Selecione")]
    for opcao in reais:
        r = gerar(opcao)
        if len(reais) == 1 or (curso and normalizar(curso_de(r)) == normalizar(curso)):
            return r
    raise ErroColeta(f"Nenhuma formação da sua conta é do curso {curso}" if reais
                     else "A tela de Definição Curricular mudou ou não abriu")

class SGA:
    def __init__(self, contexto, env, marca=None):
        self.ctx, self.env = contexto, env
        self.marca, self.versao = marca, impressao(env, "SGA")
        self.curso = ""
        self.pagina = None
        self.falha_login = None
        self.html_limite = ""

    def entrar(self):
        if self.falha_login:          # não repete senha errada, para não bloquear a conta
            raise self.falha_login
        if self.pagina:
            return self.pagina
        p = self.ctx.new_page()
        p.goto(f"{BASE}/sgaaluno4/", wait_until="load", timeout=60000)
        p.wait_for_timeout(1500)
        if "Login" in p.url:
            usuario, senha = self.env.get("SGA_USUARIO"), self.env.get("SGA_SENHA")
            if not usuario or not senha:
                self.falha_login = ErroColeta("Informe usuário e senha do SGA na tela Dados")
                raise self.falha_login
            if self.marca and self.marca.exists() and self.marca.read_text() == self.versao:
                self.falha_login = ErroColeta("O SGA já recusou este login. Digite a senha de novo na tela Dados")
                raise self.falha_login
            # marcado antes de enviar: nem um estouro de tempo faz a senha ser enviada de novo
            self.falha_login = ErroColeta("O login no SGA não terminou. Tente de novo mais tarde")
            p.select_option("select", self.env.get("SGA_MODALIDADE") or "9")   # 9 = Graduação
            p.fill("input[type=text]", usuario)
            p.fill("input[type=password]", senha)
            p.click('input[value="Entrar"]')
            p.wait_for_timeout(5000)
            if "Login" in p.url:
                self.falha_login = ErroColeta("O SGA recusou o login. Confira usuário e senha na tela Dados")
                if self.marca:
                    self.marca.write_text(self.versao)
                raise self.falha_login
            self.falha_login = None
        self.pagina = p
        return p

    def perfil(self, destino):
        p = self.entrar()
        for _ in range(2):
            p.goto(DEFINICAO, wait_until="networkidle", timeout=60000)
            p.wait_for_timeout(1500)
            try:
                linha = cabecalho.extrair(p.inner_text("body"))
                destino.write_text(linha, encoding="utf-8")
                self.curso = cabecalho.parse(linha)["curso"]
                return
            except ValueError as e:
                falha = str(e)
        raise ErroColeta(falha)

    def curriculo(self, destino):
        p = self.entrar()
        pdf = []

        def capturar(rota):
            resposta = rota.fetch()
            corpo = resposta.body()
            if corpo[:4] == b"%PDF":
                pdf.append(corpo)
            rota.fulfill(response=resposta, body=corpo)

        antes = set(self.ctx.pages)
        self.ctx.route("**/Crystal/Relatorio/**", capturar)
        try:
            def abrir():
                for _ in range(2):      # a primeira visita depois de um tempo parado às vezes vem incompleta
                    p.goto(DEFINICAO, wait_until="networkidle", timeout=60000)
                    p.wait_for_timeout(1500)
                    seletor = p.locator("select").first
                    opcoes = seletor.locator("option").all_inner_texts()
                    if len(opcoes) > 1:
                        return seletor, opcoes
                raise ErroColeta("A tela de Definição Curricular mudou ou não abriu")

            def gerar(opcao):
                seletor = abrir()[0]
                pdf.clear()
                seletor.select_option(label=opcao)
                p.get_by_text("Visualizar Relatório").or_(p.locator('input[value="Visualizar Relatório"]')).first.click()
                for _ in range(60):
                    if pdf:
                        return pdf[-1]
                    p.wait_for_timeout(1000)
                raise ErroColeta("O SGA não gerou o relatório do currículo")

            def curso_de(corpo):
                return relatorio.curso_de(relatorio.texto_pdf(io.BytesIO(corpo)))

            escolhido = relatorio_do_curso(abrir()[1], gerar, curso_de, self.curso)
        finally:
            self.ctx.unroute("**/Crystal/Relatorio/**")
            for nova in set(self.ctx.pages) - antes:     # o relatório abre em janelas à parte
                nova.close()
        destino.write_bytes(escolhido)

    def turmas(self, destino):
        p = self.entrar()
        antes = set(self.ctx.pages)
        try:
            p.goto(f"{BASE}/sgaaluno4/SilverStream/Pages/pgAln_PmInstrucoesSPE.html", wait_until="networkidle", timeout=60000)
            if not p.evaluate("() => typeof abreSolicitacao === 'function'"):
                raise ErroColeta("A solicitação de plano de estudos está fechada no SGA")
            p.evaluate("() => { abreSolicitacao(); }")
            for _ in range(60):
                p.wait_for_timeout(1000)
                frame = next((f for pg in self.ctx.pages if pg not in antes or pg == p
                              for f in pg.frames if "PmTurmas.html" in f.url), None)
                if frame:
                    frame.wait_for_load_state("load")
                    anterior = 0
                    for _ in range(20):             # espera a lista parar de crescer
                        p.wait_for_timeout(2000)
                        html = frame.content()
                        atual = html.count("Turma ")
                        if atual and atual == anterior:
                            destino.write_text(html, encoding="utf-8")
                            self.html_limite = next((f.content() for f in frame.page.frames if "PmTurmasOpcao.html" in f.url), "")
                            return
                        anterior = atual
                    break
            raise ErroColeta("A tela de turmas não abriu (período de solicitação fechado?)")
        finally:
            for extra in set(self.ctx.pages) - antes:
                extra.close()

    def limite(self, destino):
        """Só depois de `turmas`: o limite aparece na mesma janela."""
        destino.write_text(str(relacao.limite(self.html_limite)), encoding="utf-8")

    def html(self, caminho) -> str:
        """Abre uma página do SGA, só para ler."""
        p = self.entrar()
        p.goto(f"{BASE}{caminho}", wait_until="load", timeout=60000)
        if "Login" in p.url:
            raise ErroColeta("A sessão do SGA caiu no meio da leitura")
        return p.content()
