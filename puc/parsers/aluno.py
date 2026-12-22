"""Nome e foto lidos do Canvas."""
import json
import pathlib

def parse(caminho) -> dict:
    d = json.loads(pathlib.Path(caminho).read_text(encoding="utf-8"))
    if not d.get("nome"):
        raise ValueError("O Canvas não devolveu o nome")
    return {"nome": d["nome"], "foto": d.get("foto", "")}
