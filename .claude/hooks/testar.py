"""Depois de editar: roda só os testes ligados ao arquivo. Falha volta para quem editou."""
import json
import pathlib
import subprocess
import sys

raiz = pathlib.Path(__file__).resolve().parents[2]
arquivo = pathlib.Path(json.load(sys.stdin).get("tool_input", {}).get("file_path") or "")
if raiz not in arquivo.parents:
    sys.exit(0)
nome, alvos = arquivo.stem, []
if arquivo.suffix == ".js" and "web" in arquivo.parts:
    r = subprocess.run(["node", "--check", str(arquivo)], capture_output=True, text=True)
    if r.returncode:
        sys.exit(print(r.stderr[-1500:], file=sys.stderr) or 2)
    alvos = [["node", "--test", str(t)] for t in [raiz / "tests" / f"{nome}.test.js"] if t.exists()]
elif arquivo.suffix == ".py":
    testes = [arquivo] if nome.startswith("test_") else [raiz / "tests" / f"test_{nome}.py"]
    alvos = [["uv", "run", "pytest", "-q", "-x", str(t)] for t in testes if t.exists()]
for alvo in alvos:
    try:
        r = subprocess.run(alvo, cwd=raiz, capture_output=True, text=True, timeout=45)
    except subprocess.TimeoutExpired:
        continue
    if r.returncode:
        sys.exit(print((r.stdout + r.stderr)[-2500:], file=sys.stderr) or 2)
