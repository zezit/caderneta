"""O app não usa IA nem adivinha: mesmas entradas, mesma saída, e só fala com a PUC."""
import pathlib
import re

RAIZ = pathlib.Path(__file__).parent.parent
FONTES = [p for pasta in ("puc", "web") for p in sorted((RAIZ / pasta).rglob("*")) if p.suffix in (".py", ".js", ".html")]
PROIBIDO = re.compile(r"\b(openai|anthropic|gemini|ollama|langchain|transformers|huggingface|difflib|fuzzywuzzy|rapidfuzz|import random|Math\.random)\b", re.I)
HOSTS = {"www.sistemas.pucminas.br", "pucminas.instructure.com", "login.microsoftonline.com", "schemas.openxmlformats.org",
         "localhost:8765", "fonts.googleapis.com", "fonts.gstatic.com", "www.w3.org"}

def test_sem_ia_sem_sorteio_e_sem_comparacao_aproximada():
    achados = [(p.name, m[0]) for p in FONTES for m in PROIBIDO.finditer(p.read_text(encoding="utf-8"))]
    pacotes = (RAIZ / "uv.lock").read_text(encoding="utf-8")
    assert achados == [] and not re.search(r'name = "(openai|anthropic|langchain|transformers|torch|scikit-learn|rapidfuzz)', pacotes)

def test_so_fala_com_a_puc():
    hosts = {h for p in FONTES for h in re.findall(r"https?://([A-Za-z0-9.:-]+)", p.read_text(encoding="utf-8"))}
    assert hosts <= HOSTS, hosts - HOSTS
