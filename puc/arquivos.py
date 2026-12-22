"""Arquivos do Canvas baixados a pedido: um por pasta, em data/arquivos/<id>/<nome>.
A data de cada cópia é a que o Canvas informou, para saber quando o professor trocou o arquivo."""
import datetime
import errno
import json
import os
import pathlib
import re
import shutil
import unicodedata
from urllib.parse import quote
from .sync import ErroColeta
from .texto import data_local

MAXIMO = 500 * 1024 * 1024
MAX_IDS = 200
_PARTE = 256 * 1024
_RESERVADOS = re.compile(r"(CON|PRN|AUX|NUL|COM\d|LPT\d)(\..*)?", re.I)      # nomes que o Windows não aceita
# só o que o navegador mostra sem executar nada; decidido pelo começo do arquivo, não pelo nome
_ASSINATURAS = ((b"%PDF-", "application/pdf"), (b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"),
                (b"GIF87a", "image/gif"), (b"GIF89a", "image/gif"))

def nome_seguro(nome, id) -> str:
    """Nome que não sai da pasta, não fica oculto e cabe no disco. O que não sobra vira "arquivo-<id>"."""
    n = unicodedata.normalize("NFC", nome or "")
    n = "".join(c for c in n if unicodedata.category(c)[0] != "C")            # controle e inversão de texto
    n = re.sub(r'[/\\:*?"<>|]', "_", n).strip(" .")
    base, ponto, final = n.rpartition(".")
    if not ponto or not re.fullmatch("[A-Za-z0-9]{1,12}", final):
        base, final = n, ""
    final = f".{final}" if final else ""
    n = base.encode()[:180 - len(final.encode())].decode(errors="ignore").strip(" .") + final
    n = n.strip(" .")
    return f"arquivo-{id}" if not n else f"_{n}" if _RESERVADOS.fullmatch(n) else n

def ler_pedido(corpo) -> list:
    """{"ids": [1, 2]} vira [1, 2], sem repetir. Qualquer outra coisa é ValueError."""
    pedido = json.loads(corpo)
    ids = pedido.get("ids") if isinstance(pedido, dict) and set(pedido) == {"ids"} else None
    if not isinstance(ids, list) or not 0 < len(ids) <= MAX_IDS or not all(type(i) is int and 0 < i < 2**53 for i in ids):
        raise ValueError("pedido inválido")
    return list(dict.fromkeys(ids))

def _da_pasta(pasta):
    return next((a for a in sorted(pasta.iterdir()) if a.is_file() and not a.is_symlink()), None) if pasta.is_dir() else None

def caminho(raiz, id):
    """O arquivo guardado deste id, ou None."""
    return _da_pasta(pathlib.Path(raiz) / id) if re.fullmatch(r"[0-9]{1,20}", id) else None

def listar(raiz) -> dict:
    raiz = pathlib.Path(raiz)
    if not raiz.is_dir():
        return {}
    achados = ((p.name, caminho(raiz, p.name)) for p in sorted(raiz.iterdir()))
    return {i: {"nome": a.name, "tamanho": a.stat().st_size, "quando": _quando(a)} for i, a in achados if a}

def _quando(arquivo) -> str:
    """No mesmo formato das datas da tela."""
    return data_local(datetime.datetime.fromtimestamp(arquivo.stat().st_mtime, datetime.UTC).isoformat())

def cabecalhos(arquivo) -> dict:
    with arquivo.open("rb") as f:
        inicio = f.read(16)
    tipo = next((t for marca, t in _ASSINATURAS if inicio.startswith(marca)), None)
    return {"Content-Type": tipo or "application/octet-stream",
            "Content-Disposition": f"{'inline' if tipo else 'attachment'}; filename*=UTF-8''{quote(arquivo.name, safe='')}",
            "Content-Length": str(arquivo.stat().st_size), "X-Content-Type-Options": "nosniff", "Cross-Origin-Resource-Policy": "same-origin",
            "Content-Security-Policy": "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"}

def _baixar_um(canvas, id, info, raiz, andamento):
    tamanho = info.get("size")
    if info.get("locked_for_user") or not info.get("url"):
        raise ErroColeta("O professor bloqueou este arquivo")
    if type(tamanho) is not int:
        raise ErroColeta("O Canvas não informou o tamanho")
    if tamanho > MAXIMO:
        raise ErroColeta("Passa de 500 MB: baixe direto no Canvas")
    pasta, provisorio = raiz / str(id), raiz / f".parcial-{id}"
    mudou = datetime.datetime.fromisoformat(info["updated_at"]).timestamp() if info.get("updated_at") else None
    atual = _da_pasta(pasta)
    # uma cópia sem a data do Canvas tem a do download, que é posterior ao que ela contém
    if atual and atual.stat().st_size == tamanho and (mudou is None or mudou <= atual.stat().st_mtime):
        return
    copia = provisorio / nome_seguro(info.get("display_name"), id)
    provisorio.mkdir(mode=0o700)
    try:
        recebido = 0
        with canvas.abrir(info["url"]) as origem, copia.open("wb") as destino:
            while parte := origem.read(_PARTE):
                recebido += len(parte)
                if recebido > tamanho:
                    break
                destino.write(parte)
                andamento(recebido, tamanho)
        if recebido != tamanho:
            raise ErroColeta("Veio com tamanho diferente do informado pelo Canvas. Tente de novo")
        if mudou is not None:
            os.utime(copia, (mudou, mudou))
        shutil.rmtree(pasta, ignore_errors=True)
        provisorio.rename(pasta)
    finally:
        shutil.rmtree(provisorio, ignore_errors=True)

def baixar(canvas, ids, raiz, avisar=lambda andamento: None) -> list:
    """Baixa um por vez. O que falha entra na lista devolvida e não impede os outros; disco cheio para tudo."""
    raiz = pathlib.Path(raiz)
    raiz.mkdir(mode=0o700, parents=True, exist_ok=True)
    for sobra in raiz.glob(".parcial-*"):                 # de uma vez em que o app foi fechado no meio
        shutil.rmtree(sobra, ignore_errors=True)
    canvas.entrar()
    falhas = []
    def passo(feitos, nome="", recebido=0, tamanho=0):
        avisar({"total": len(ids), "feitos": feitos, "nome": nome, "recebido": recebido, "tamanho": tamanho, "falhas": list(falhas)})
    for n, id in enumerate(ids):
        nome = ""
        try:
            info = canvas.api(f"/files/{id}")
            if not info:
                raise ErroColeta("O Canvas não deixa abrir este arquivo")
            nome = info.get("display_name") or ""
            passo(n, nome)
            _baixar_um(canvas, id, info, raiz, lambda recebido, tamanho: passo(n, nome, recebido, tamanho))
        except Exception as e:
            if isinstance(e, OSError) and e.errno in (errno.ENOSPC, errno.EDQUOT):
                raise ErroColeta(f"Sem espaço em disco. O download parou em {n} de {len(ids)}: libere espaço e tente de novo") from None
            # outras mensagens podem trazer o endereço assinado
            mensagem = str(e) if isinstance(e, ErroColeta) else f"O download parou no meio ({type(e).__name__})"
            falhas.append({"id": id, "nome": nome, "mensagem": mensagem[:200]})
    passo(len(ids))
    return falhas
