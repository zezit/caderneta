"""Conversões usadas pelas integrações do Canvas. Tudo por regra fixa."""
import datetime
import html
import re
from zoneinfo import ZoneInfo
from .collect.canvas import HOST

_LOCAL = ZoneInfo("America/Sao_Paulo")
_SEGREDO = re.compile(r"(?i)(verifier|sf_verifier|[\w-]*token|jwt|sig|signature|x-amz-[\w-]+)=")

def data_local(iso) -> str | None:
    """"2026-12-22T02:59:59Z" vira "2026-12-21T23:59" no horário de Brasília."""
    if not iso:
        return None
    return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(_LOCAL).strftime("%Y-%m-%dT%H:%M")

def sem_html(corpo) -> str:
    """Só o texto, com uma linha por parágrafo."""
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", corpo or "")
    t = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr)>", "\n", t)
    t = re.sub(r"(?i)</?(a|abbr|b|em|font|i|mark|s|small|span|strong|sub|sup|u)\b[^>]*>", "", t)      # não separam palavras
    linhas = (" ".join(l.split()) for l in html.unescape(re.sub(r"<[^>]+>", " ", t)).split("\n"))
    return "\n".join(l for l in linhas if l)

def curso(c: dict) -> dict:
    """Nome curto e semestre de um espaço do Canvas. Nome em branco usa o código do curso."""
    nome = " ".join(re.sub(r"[\u2800\u200b-\u200f\ufeff]", " ", c.get("name") or "").split())
    nome = nome or " ".join((c.get("course_code") or "").split()) or f"Curso {c['id']}"
    termo = ((c.get("term") or {}).get("name") or "")
    semestre = re.search(r"(20\d\d)/([12])", termo) or re.search(r"(20\d\d)/([12])\b", nome)
    return {"id": c["id"], "nome": nome.split(" - ")[0].strip() if "Coordena" not in nome else nome, "completo": nome,
            "semestre": f"{semestre[1]}/{semestre[2]}" if semestre else ""}

# ---------- endereços e html ----------
def endereco(url):
    """Arquivo do Canvas vira só o endereço com o id; dos outros saem os parâmetros de acesso temporário."""
    if not url:
        return url
    if m := re.match(r"https?://([\w-]+\.)*instructure\.com/(?:[^?#]*/)?files/(\d+(?:~\d+)?)(?=[/?#]|$)", url):
        return f"https://{url.split('/')[2]}/files/{m[2]}"
    base, cerquilha, final = url.partition("#")
    base, _, busca = base.partition("?")
    junta = "&amp;" if "&amp;" in busca else "&"
    resto = junta.join(p for p in busca.split(junta) if p and not _SEGREDO.match(p))
    return base + (f"?{resto}" if resto else "") + (cerquilha + final if not _SEGREDO.match(final) else "")

def _atributo(tag, nome):
    m = re.search(rf"""(?i)\s{nome}\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag)
    return ((m[1] or m[2] or "") if m else "").strip()

def _trocar(tag):
    """Imagem e vídeo de fora não abrem na página isolada: viram link. Fórmula vira o texto dela."""
    imagem, alt = tag[1:4].lower() == "img", _atributo(tag, "alt") or _atributo(tag, "title")
    src = _atributo(tag, "src")
    if imagem and alt.startswith("LaTeX:"):
        return f"<code>{alt[6:].strip()}</code>"
    if imagem and src.startswith("data:"):
        return tag
    rotulo = ("Imagem" if imagem else "Conteúdo incorporado") + (f": {alt}" if alt else "")
    return f'<a href="{src}">{rotulo}</a>' if src else ""

def limpar(corpo) -> str:
    """HTML do Canvas sem scripts nem endereços de acesso temporário, com imagens e vídeos de fora como links."""
    h = re.sub(r"(?is)<script\b.*?(</script\s*>|$)", "", corpo or "")
    h = re.sub(r"""(=\s*["'])/(?!/)""", rf"\g<1>{HOST}/", h)
    h = re.sub(r"(?is)<(?:img|iframe)\b[^>]*>", lambda m: _trocar(m[0]), h)
    h = re.sub(r"(?i)</iframe\s*>", "", h)
    h = re.sub(r"https?://[^\s\"'<>]+", lambda m: endereco(m[0]), h)
    return re.sub(r"(?i)\bverifier=[^&\"'\s<>]*", "", h)

def limpar_texto(texto) -> str:
    """Texto puro: só mexe nos endereços que levam o acesso temporário do Canvas. Um convite com "token" continua inteiro."""
    return re.sub(r"https?://[^\s\"'<>]+", lambda m: endereco(m[0]) if "verifier=" in m[0].lower() else m[0], texto or "")
