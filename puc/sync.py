"""Orquestra a atualização: nada que falhe substitui uma cópia boa."""
import datetime
import json
import pathlib
import shutil
import time

ARQUIVOS = {"perfil": "perfil.txt", "aluno": "aluno.json", "optativas": "optativas.pdf", "calendario": "calendario.pdf", "matricula": "matricula.html", "limite": "limite.txt", "curriculo": "curriculo.pdf", "sga_turmas": "sga_turmas.html",
            "grade_coreu": "grade_coreu.pdf", "humanidades": "humanidades.xlsx"}

class ErroColeta(Exception):
    """Falha com mensagem pronta para mostrar ao usuário."""

class NaoSeAplica(ErroColeta):
    """A fonte não serve para este aluno. Não é erro, e uma cópia antiga dela não vale mais."""

def ler_status(dados) -> dict:
    try:
        return json.loads((pathlib.Path(dados) / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}

def gravar(caminho, objeto):
    provisorio = caminho.with_suffix(".tmp")
    provisorio.write_text(json.dumps(objeto, ensure_ascii=False), encoding="utf-8")
    provisorio.replace(caminho)

def ler_brutos(dados, parsers) -> dict:
    caminhos = {fonte: pathlib.Path(dados) / "raw" / nome for fonte, nome in ARQUIVOS.items()}
    return {fonte: parsers[fonte](c) if c.exists() else None for fonte, c in caminhos.items()}

def remontar(dados, montar, parsers):
    """Gera dados.json a partir das cópias brutas já validadas."""
    gravar(pathlib.Path(dados) / "dados.json", montar(ler_brutos(dados, parsers)))

def _conferir_queda(novo, parser, antigo):
    if not isinstance(novo, list) or not antigo.exists():
        return
    try:
        antes = len(parser(antigo))
    except Exception:
        return
    if len(novo) < antes / 2:
        raise ErroColeta(f"Veio com menos da metade dos itens ({len(novo)} contra {antes}). "
                         f"Se estiver certo, apague data/raw/{antigo.name} e atualize")

def rodar(dados, coletores, montar, parsers, avisar=lambda fonte, segundos: None) -> dict:
    dados = pathlib.Path(dados)
    raw, novo = dados / "raw", dados / "novo"
    raw.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(novo, ignore_errors=True)
    novo.mkdir()
    status = ler_status(dados)
    novos = {}

    def falhou(fonte, mensagem):
        status[fonte] = {"ok": False, "quando": anterior.get(fonte, {}).get("quando", ""), "mensagem": mensagem}

    anterior = dict(status)
    for fonte, coletar in coletores.items():
        destino, inicio = novo / ARQUIVOS[fonte], time.monotonic()
        try:
            coletar(destino)
            _conferir_queda(parsers[fonte](destino), parsers[fonte], raw / ARQUIVOS[fonte])
            novos[fonte] = destino
            status[fonte] = {"ok": True, "quando": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"), "mensagem": ""}
        except NaoSeAplica as e:
            (raw / ARQUIVOS[fonte]).unlink(missing_ok=True)
            status[fonte] = {"ok": True, "quando": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
                             "mensagem": str(e), "nao_se_aplica": True}
        except Exception as e:
            falhou(fonte, str(e).split("\n")[0][:200] or type(e).__name__)
        avisar(fonte, time.monotonic() - inicio)
    try:
        brutos = {}
        for fonte, nome in ARQUIVOS.items():
            caminho = novos.get(fonte, raw / nome)
            brutos[fonte] = parsers[fonte](caminho) if caminho.exists() else None
        resultado = montar(brutos)
    except Exception as e:
        for fonte in novos:
            falhou(fonte, f"Lido, mas não usado: {str(e).splitlines()[0][:160]}")
        gravar(dados / "status.json", status)
        shutil.rmtree(novo, ignore_errors=True)
        raise
    for fonte, destino in novos.items():
        destino.replace(raw / ARQUIVOS[fonte])
    gravar(dados / "dados.json", resultado)
    gravar(dados / "status.json", status)
    shutil.rmtree(novo, ignore_errors=True)
    return status
