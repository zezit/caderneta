"""Antes de cada ferramenta: barra leitura do login e dos dados pessoais. Sai com 2 para bloquear."""
import json
import re
import sys

e = json.load(sys.stdin).get("tool_input", {})
caminho = str(e.get("file_path") or e.get("path") or e.get("notebook_path") or "")
comando = str(e.get("command") or "")
if re.search(r"(^|/)\.env(\.novo)?$", caminho) or re.search(r"(^|/)data/(raw|brutos|modulos|perfil|arquivos|conta-anterior|modulos-anteriores)", caminho):
    sys.exit(print("Bloqueado: login e dados pessoais não são lidos direto. Use contagens pelo app.", file=sys.stderr) or 2)
if re.search(r"\b(cat|less|more|head|tail|bat|grep|rg|sed|awk|source|strings|xxd|cp|mv|curl)\b[^|;&]*(?<![\w.-])(\./|[\w~/.-]*/)?\.env(?![\w.])", comando):
    sys.exit(print("Bloqueado: o .env só é lido pelo próprio app.", file=sys.stderr) or 2)
if re.search(r"\bgit\s+(push\b.*\s(-f|--force)|add\s+(-f|--force))\b", comando):
    sys.exit(print("Bloqueado: sem push forçado e sem forçar arquivo ignorado.", file=sys.stderr) or 2)
