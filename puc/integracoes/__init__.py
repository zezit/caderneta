"""Cada arquivo desta pasta é uma integração e precisa de:

SISTEMA  "canvas" ou "sga": qual cliente `coletar` recebe
TITULO   nome na tela Dados
ORIGEM   de onde vem, em poucas palavras
LISTA    chave do resultado com os itens: se vier vazia depois de já ter tido itens, fica a cópia anterior
coletar(cliente) -> cópia bruta, só com tipos de JSON. É a única parte que usa a rede, sempre com GET.
montar(bruto) -> dict que a tela usa. Função pura: sem rede, sem relógio, sem palpite.
novidades(resultado) -> {chave: {tipo, titulo, curso, detalhe, tela, item}}, opcional e pura: o que avisar quando a chave aparecer
         ou o detalhe (texto) mudar. `item` é o que o abrirItem da tela recebe. Ver puc/novidades.py.
"""
import importlib
import pkgutil

def todas() -> dict:
    return {n: importlib.import_module(f"{__name__}.{n}") for n in sorted(m.name for m in pkgutil.iter_modules(__path__))}
