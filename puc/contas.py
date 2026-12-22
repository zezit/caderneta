"""Credenciais no .env. A interface grava e consulta, mas nunca recebe uma senha de volta."""
import hashlib
import os
import pathlib

CAMPOS = ("SGA_USUARIO", "SGA_SENHA", "CANVAS_USUARIO", "CANVAS_SENHA")

def ler_env(caminho) -> dict:
    caminho = pathlib.Path(caminho)
    if not caminho.exists():
        return {}
    r = {}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if "=" in linha and not linha.lstrip().startswith("#"):
            chave, valor = linha.split("=", 1)
            valor = valor.strip()
            if len(valor) > 1 and valor[0] == valor[-1] and valor[0] in "\"'":
                valor = valor[1:-1]
            r[chave.strip()] = valor
    return r

def resumo(caminho) -> dict:
    env = ler_env(caminho)
    return {s: {"usuario": env.get(f"{s.upper()}_USUARIO", ""), "senha_salva": bool(env.get(f"{s.upper()}_SENHA"))}
            for s in ("sga", "canvas")}

def impressao(env: dict, sistema: str) -> str:
    """Identifica um par usuário/senha sem guardar a senha: é o que marca um login recusado."""
    par = f"{env.get(sistema + '_USUARIO')}\0{env.get(sistema + '_SENHA')}"
    return hashlib.sha256(par.encode()).hexdigest()

def salvar(caminho, novos) -> set:
    """Grava os campos preenchidos; campo vazio mantém o que estava. Devolve os sistemas em que o usuário mudou."""
    if not isinstance(novos, dict):
        raise ValueError("Dados inválidos")
    mudar = {}
    for campo, valor in novos.items():
        chave = str(campo).upper()
        if chave not in CAMPOS or not isinstance(valor, str) or len(valor.splitlines()) > 1:
            raise ValueError("Dados inválidos")
        if valor:
            mudar[chave] = valor
    caminho = pathlib.Path(caminho)
    atual = ler_env(caminho)
    senha_informada = any(k.endswith("_SENHA") for k in mudar)
    trocou = {s for s in ("sga", "canvas")
              if atual.get(f"{s.upper()}_USUARIO") and mudar.get(f"{s.upper()}_USUARIO", atual[f"{s.upper()}_USUARIO"]) != atual[f"{s.upper()}_USUARIO"]}
    if not senha_informada and all(atual.get(k) == v for k, v in mudar.items()):
        return trocou
    linhas = caminho.read_text(encoding="utf-8").splitlines() if caminho.exists() else []
    linhas = [l for l in linhas if l.lstrip().startswith("#") or l.split("=", 1)[0].strip() not in mudar]
    linhas += [f'{k}="{v}"' for k, v in mudar.items()]
    temporario = caminho.with_name(caminho.name + ".novo")
    temporario.unlink(missing_ok=True)
    with os.fdopen(os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    os.replace(temporario, caminho)
    return trocou
