"""Leitura do Canvas: arquivos da página da coordenação do curso."""
import base64
import datetime
import json
import re
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from ..comum import METRO, normalizar
from ..contas import impressao
from ..sync import ErroColeta, NaoSeAplica

HOST = "https://pucminas.instructure.com"
PRECISA_LOGIN = "O Canvas pediu confirmação ou recusou o login. Use Conectar Canvas na tela Dados"

# cinco de cada vez; 429 e 5xx são repetidos duas vezes, com espera fixa
_BUSCAR = """async ({caminhos, token}) => {
  const r = {}, fila = [...caminhos], cabecalhos = {Accept: 'application/json', ...(token ? {Authorization: 'Bearer ' + token} : {})};
  const pedir = async url => {
    for (let vez = 0; ; vez++) {
      let x = null;
      try { x = await fetch(url, {headers: cabecalhos}); } catch {}
      /* o Canvas também avisa excesso de pedidos com 403: não é item fechado */
      const cheio = x && (x.status === 429 || x.status === 403 && /rate limit/i.test(await x.clone().text()));
      if (x && x.status < 500 && !cheio) return x;
      if (vez === 2) return cheio ? {ok: false, status: 429} : x;
      await new Promise(f => setTimeout(f, 1500));
    }
  };
  const ler = async caminho => {
    let url = '/api/v1' + caminho, corpo = null;
    while (url) {
      const x = await pedir(url);
      if (!x || !x.ok) return {status: x ? (corpo === null ? x.status : 502) : 0};      /* página do meio negada: lista cortada, não fechada */
      const parte = JSON.parse((await x.text()).replace(/^while\\(1\\);/, ''));
      corpo = corpo && Array.isArray(parte) ? corpo.concat(parte) : parte;
      url = Array.isArray(parte) ? ((x.headers.get('link') || '').match(/<([^>]+)>;\\s*rel="next"/) || [])[1] : null;
    }
    return {status: 200, corpo};
  };
  await Promise.all([1, 2, 3, 4, 5].map(async () => { while (fila.length) { const c = fila.shift(); try { r[c] = await ler(c); } catch { r[c] = {status: 0}; } } }));
  return r;
}"""

# o Canvas e o depósito de arquivos da Instructure (inst-fs)
_DOMINIOS = ("instructure.com", "inscloudgate.net", "canvas-user-content.com")

def do_canvas(url) -> bool:
    try:
        u = urlsplit(url or "")
        return (u.scheme == "https" and u.username is None and u.port in (None, 443)
                and any(f".{u.hostname}".endswith(f".{d}") for d in _DOMINIOS))
    except ValueError:
        return False

class _SoCanvas(urllib.request.HTTPRedirectHandler):
    """Confere cada salto do download. A sessão só acompanha pedidos ao próprio Canvas, nunca ao depósito."""
    def __init__(self, sessao):
        self.sessao = sessao

    def pedido(self, url):
        if not do_canvas(url):
            raise ErroColeta("O arquivo aponta para um endereço fora do Canvas")
        do_site = f"https://{urlsplit(url).hostname}" == HOST
        return urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", **(self.sessao if do_site else {})})

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return self.pedido(newurl)

def sigla(curso: str) -> str:
    """Iniciais como nos nomes dos arquivos da coordenação: ES, CC, EC, CD, ADS."""
    return "".join(p[0] for p in normalizar(curso).split() if p not in ("DE", "DA", "DO", "DAS", "DOS", "E", "EM", "PARA"))

class Canvas:
    def __init__(self, contexto, env, marca=None, perfil=None):
        self.ctx, self.env = contexto, env
        self.perfil = perfil or (lambda: {})
        self.marca, self.versao = marca, impressao(env, "CANVAS")
        self._arquivos = None
        self.paginas = {}
        self._aba = None
        self._cursos = None
        self.falha = None

    def _pedir(self, caminho):
        url = caminho if caminho.startswith("http") else f"{HOST}/api/v1{caminho}"
        cabecalhos = {"Accept": "application/json"}
        if self.env.get("CANVAS_TOKEN"):
            cabecalhos["Authorization"] = f"Bearer {self.env['CANVAS_TOKEN']}"
        return self.ctx.request.get(url, headers=cabecalhos, timeout=60000)

    def conectado(self) -> bool:
        return self._pedir("/users/self").ok

    def _resposta(self, caminho):
        """403/404 é item indisponível. Qualquer outro erro interrompe, para não usar lista pela metade."""
        r = self._pedir(caminho)
        if r.status in (403, 404):
            return None
        if not r.ok:
            raise ErroColeta(f"O Canvas respondeu com erro {r.status}. Tente de novo mais tarde")
        return r

    def api(self, caminho):
        r = self._resposta(caminho)
        return json.loads(r.text().removeprefix("while(1);")) if r else None

    def abrir(self, url):
        """Resposta de um download, para ler aos poucos: o navegador guardaria o arquivo inteiro na memória."""
        sessao = {"Cookie": "; ".join(f"{c['name']}={c['value']}" for c in self.ctx.cookies(HOST))}
        if self.env.get("CANVAS_TOKEN"):
            sessao["Authorization"] = f"Bearer {self.env['CANVAS_TOKEN']}"
        saltos = _SoCanvas(sessao)
        try:
            return urllib.request.build_opener(saltos).open(saltos.pedido(url), timeout=60)
        except urllib.error.HTTPError as e:
            raise ErroColeta(f"O Canvas recusou o download ({e.code})") from None
        except urllib.error.URLError:
            raise ErroColeta("Não consegui falar com o Canvas. Confira a internet") from None

    def lista(self, caminho):
        url, tudo = caminho, []
        while url:
            r = self._resposta(url)
            if not r:
                break
            tudo += json.loads(r.text().removeprefix("while(1);"))
            proxima = re.search(r'<([^>]+)>;\s*rel="next"', r.headers.get("link", ""))
            url = proxima[1] if proxima else None
        return tudo

    def preencher_login(self, pagina):
        """Login Microsoft com o que houver no .env. Devolve True se chegou a enviar a senha."""
        usuario, senha = self.env.get("CANVAS_USUARIO"), self.env.get("CANVAS_SENHA")
        pagina.goto(f"{HOST}/login/microsoft/213", wait_until="load", timeout=60000)
        pagina.wait_for_timeout(2000)
        if pagina.url.startswith(HOST) or not usuario or not senha:
            return False
        enviou = False
        for seletor, valor in (("#i0116", usuario), ("#i0118", senha)):
            campo = pagina.locator(seletor)
            try:
                campo.wait_for(state="visible", timeout=15000)
            except Exception:
                continue
            campo.fill(valor)
            campo.press("Enter")
            enviou = enviou or seletor == "#i0118"
            pagina.wait_for_timeout(2500)
        manter = pagina.locator("#idSIButton9")      # "Continuar conectado?"
        if manter.count() and pagina.locator("#KmsiCheckboxField").count():
            manter.click()
        pagina.wait_for_timeout(4000)
        return enviou

    def login_na_janela(self, pagina, limite=300):
        """Preenche o que der e espera a pessoa terminar; a confirmação em duas etapas é dela."""
        try:
            self.preencher_login(pagina)
        except Exception:
            pass                    # a tela mudou ou a pessoa já está digitando: ela termina na janela
        for _ in range(limite):
            if pagina.is_closed():
                break
            no_canvas = pagina.url.startswith(HOST) and not urlsplit(pagina.url).path.startswith("/login")
            if no_canvas and self.conectado():
                return
            try:
                pagina.wait_for_timeout(1000)
            except Exception:
                break
        else:
            raise ErroColeta("O login não terminou a tempo. Tente de novo")
        raise ErroColeta("A janela foi fechada antes de terminar o login")

    def entrar(self):
        if self.falha:
            raise self.falha
        if self.conectado():
            return
        self.falha = ErroColeta(PRECISA_LOGIN)
        ja_recusado = self.marca and self.marca.exists() and self.marca.read_text() == self.versao
        if not self.env.get("CANVAS_TOKEN") and not ja_recusado:
            pagina = self.ctx.new_page()
            enviou = False
            try:
                enviou = self.preencher_login(pagina)
            finally:
                pagina.close()
            if self.conectado():
                self.falha = None
                return
            if enviou and self.marca:
                self.marca.write_text(self.versao)     # só tenta de novo se o .env mudar ou após "login"
        raise self.falha

    def _buscar(self, caminhos) -> dict:
        if self._aba is None:
            self._aba = self.ctx.new_page()
            self._aba.goto(f"{HOST}/api/v1/users/self", wait_until="load", timeout=60000)   # página leve, mesma origem
        return self._aba.evaluate(_BUSCAR, {"caminhos": caminhos, "token": self.env.get("CANVAS_TOKEN", "")})

    def lote(self, caminhos, tolerar=()) -> dict:
        """Várias leituras (só GET) ao mesmo tempo, com todas as páginas de cada lista.
        403/404 vira None, e 401 também se a sessão ainda vale. Qualquer outra falha interrompe: lista pela metade não serve.
        O caminho que responder com um status de `tolerar` fica fora do resultado."""
        caminhos = list(dict.fromkeys(caminhos))
        if not caminhos:
            return {}
        self.entrar()
        r = self._buscar(caminhos)
        if any(x["status"] == 401 for x in r.values()) and self._buscar(["/users/self"])["/users/self"]["status"] != 200:
            raise ErroColeta("A sessão do Canvas caiu no meio da leitura. Atualize de novo.")
        ruins = sorted(f"{c.split('?')[0]} ({x['status']})" for c, x in r.items() if x["status"] not in (200, 401, 403, 404, *tolerar))
        if ruins:
            raise ErroColeta(f"O Canvas falhou em {len(ruins)} leituras. Tente de novo mais tarde: {ruins[0]}")
        return {c: r[c]["corpo"] if r[c]["status"] == 200 else None for c in caminhos if r[c]["status"] not in tolerar}

    def cursos(self) -> list:
        """Espaços ativos com nota, período e professores. Lidos uma vez por atualização."""
        if self._cursos is None:
            caminho = ("/users/self/courses?enrollment_state=active&include[]=total_scores&include[]=term"
                       "&include[]=teachers&per_page=100")
            self._cursos = self.lote([caminho])[caminho]
            if self._cursos is None:
                raise ErroColeta("O Canvas não abriu a sua lista de cursos")
        return self._cursos

    def ids_de_arquivos(self, curso) -> set:
        """Segue os links a partir da capa, dos módulos e dos avisos até as páginas de horários."""
        base = f"/courses/{curso}"
        ano = datetime.date.today().year
        capa, avisos, modulos = (f"{base}/front_page", f"/announcements?context_codes[]=course_{curso}&start_date={ano - 1}-01-01"
                                 f"&end_date={ano + 1}-12-31&per_page=100", f"{base}/modules?per_page=100")
        inicio = self.lote([capa, avisos, modulos])
        fila, vistas, ids = set(), set(), set()

        def seguir(html):
            fila.update(s for s in re.findall(rf'/courses/{curso}/(?:pages|wiki)/([^"?#]+)', html or "")
                        if re.search(r"informac|horario|oferta|calend", s, re.I))

        seguir((inicio[capa] or {}).get("body"))
        for aviso in inicio[avisos] or []:
            seguir(aviso.get("message"))
        for itens in self.lote(f"{base}/modules/{m['id']}/items?per_page=100" for m in inicio[modulos] or []).values():
            for item in itens or []:
                if item["type"] == "Page":
                    fila.add(item["page_url"])
                elif item["type"] == "File":
                    ids.add(str(item["content_id"]))
        while (novas := sorted(fila - vistas)[:60 - len(vistas)]):
            vistas.update(novas)
            for slug, pagina in zip(novas, self.lote(f"{base}/pages/{s}" for s in novas).values()):
                corpo = (pagina or {}).get("body") or ""
                self.paginas[slug] = corpo
                seguir(corpo)
                ids.update(re.findall(r"/files/(\d+)", corpo))
        return ids

    def _curso(self) -> str:
        curso = self.perfil().get("curso")
        if not curso:
            raise ErroColeta("Não sei qual é o seu curso: atualize o SGA primeiro")
        return curso

    def coordenacao(self, cursos) -> dict:
        curso, campus = self._curso(), normalizar(self.perfil().get("campus", ""))
        achados = [c for c in cursos
                   if "COORDENA" in normalizar(c.get("name", "")) and normalizar(curso) in normalizar(c.get("name", ""))]
        if not achados:
            raise ErroColeta(f"Não achei o espaço da coordenação de {curso} no Canvas")
        do_campus = [c for c in achados if campus and campus in normalizar(c["name"])] or achados
        if len(do_campus) > 1:
            raise ErroColeta("Achei mais de um espaço da coordenação no Canvas e nenhum diz o seu campus")
        return do_campus[0]

    def padrao_coreu(self) -> str:
        p = self.perfil()
        if p.get("campus") == "Coração Eucarístico":
            raise NaoSeAplica("Você já estuda no Coração Eucarístico: as turmas vêm do SGA")
        if p.get("campus") and p["campus"] not in METRO:
            raise NaoSeAplica("Seu campus fica em outra cidade: a grade do Coração Eucarístico não serve")
        turno = p.get("turno") if p.get("turno") in ("MANHA", "TARDE", "NOITE") else "(MANHA|TARDE|NOITE)"
        return rf"^{sigla(self._curso())}-COREU-{turno}.*\.PDF$"

    def arquivos(self):
        """Arquivos citados nas páginas de horários e do semestre da coordenação."""
        if self._arquivos is not None:
            return self._arquivos
        self.entrar()
        curso = self.coordenacao(self.lista("/courses?per_page=100&enrollment_state=active"))
        ids = self.ids_de_arquivos(curso["id"])
        self._arquivos = [m for m in self.lote(f"/files/{i}" for i in sorted(ids)).values() if m and m.get("url")]
        return self._arquivos

    def escolher(self, padrao) -> dict:
        """O do semestre mais novo no nome ("1-2027"); empate ou nome sem semestre, o editado por último."""
        achados = [a for a in self.arquivos() if re.search(padrao, normalizar(a["display_name"]))]
        if not achados:
            raise ErroColeta("O arquivo não está mais nas páginas da coordenação")

        def ordem(a):
            m = re.search(r"\b([12])-(20\d\d)\b", a["display_name"])
            ano = re.search(r"20\d\d", a["display_name"])
            return (int(m[2]), int(m[1])) if m else (int(ano[0]), 0) if ano else (0, 0), a["updated_at"], int(a.get("id", 0))
        return max(achados, key=ordem)

    def _baixar(self, padrao, destino):
        r = self.ctx.request.get(self.escolher(padrao)["url"], timeout=120000)
        if not r.ok:
            raise ErroColeta(f"O Canvas recusou o download ({r.status})")
        destino.write_bytes(r.body())

    def aluno(self, destino):
        """Só nome e foto, para o topo do menu."""
        self.entrar()
        perfil = self.api("/users/self/profile") or {}
        foto, url = "", perfil.get("avatar_url") or ""
        if url and "/images/messages/" not in url:          # essa é a silhueta padrão
            r = self.ctx.request.get(url, timeout=60000)
            tipo = r.headers.get("content-type", "").split(";")[0]
            if r.ok and tipo.startswith("image/") and len(r.body()) < 500_000:
                foto = f"data:{tipo};base64,{base64.b64encode(r.body()).decode()}"
        destino.write_text(json.dumps({"nome": perfil.get("name", ""), "foto": foto}, ensure_ascii=False), encoding="utf-8")

    def optativas(self, destino):
        try:
            self._baixar(r"^OPTATIVAS.*\.PDF$", destino)
        except ErroColeta:
            raise ErroColeta("A coordenação não publicou a oferta da PUC Virtual: optativas ficam sem carga")

    def calendario(self, destino):
        self._baixar(r"^CALENDARIO.ACADEMICO.*20\d\d.*\.PDF$", destino)

    def matricula(self, destino):
        self.arquivos()
        corpo = next((c for s, c in sorted(self.paginas.items()) if "calendario" in s and "matricula" in s), "")
        if not corpo:
            raise ErroColeta("A coordenação não tem a página Calendário de Matrícula")
        destino.write_text(corpo, encoding="utf-8")

    def grade_coreu(self, destino):
        self._baixar(self.padrao_coreu(), destino)

    def humanidades(self, destino):
        self._baixar(r"^GRADE DE HORARIOS.*CULTURAS.*\.XLSX$", destino)
