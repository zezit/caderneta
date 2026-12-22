"""O repositório é público: login e dados pessoais nunca entram no git."""
import pathlib
import re
import subprocess
import pytest

RAIZ = pathlib.Path(__file__).parent.parent

def test_login_e_dados_ficam_fora_do_git():
    if not (RAIZ / ".git").exists():
        pytest.skip("cópia sem git")
    arquivos = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.splitlines()
    assert arquivos and not [a for a in arquivos if re.match(r"(data/|\.env$|\.env\.novo$)", a)]
    ignorados = subprocess.run(["git", "check-ignore", "data/dados.json", ".env", ".env.novo"], cwd=RAIZ, capture_output=True, text=True).stdout.split()
    assert len(ignorados) == 3

def test_exemplo_de_env_nao_tem_valor():
    linhas = [l for l in (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    assert linhas and all(l.endswith("=") for l in linhas)

def test_links_da_documentacao_existem():
    quebrados = []
    for doc in [*RAIZ.glob("*.md"), *(RAIZ / "docs").rglob("*.md"), *(RAIZ / ".github").rglob("*.md")]:
        texto = doc.read_text(encoding="utf-8")
        for alvo in re.findall(r"\]\(([^)#\s]+)[^)]*\)", texto) + re.findall(r'(?:src|srcset|href)="([^"#]+)"', texto):
            if not re.match(r"https?://|mailto:", alvo) and not (doc.parent / alvo).exists():
                quebrados.append(f"{doc.relative_to(RAIZ)}: {alvo}")
    assert not quebrados
