"""Confere cada data-campo das páginas da proposta contra o documento de origem (texto igual)."""
import html, json, re, sys
from pathlib import Path

def valor(doc, ptr):
    n = doc
    for p in ptr.strip("/").split("/"):
        n = n[int(p)] if isinstance(n, list) else n[p]
    return n

def fmt(v):
    if v is None: return "N/A"
    if isinstance(v, bool): return "true" if v else "false"
    return str(v)

total = erros = 0
for pagina, docpath in [a.split("=") for a in sys.argv[1:]]:
    doc = json.loads(Path(docpath).read_text(encoding="utf-8"))
    for ptr, txt in re.findall(r'data-campo="([^"]+)">([^<]*)<', Path(pagina).read_text(encoding="utf-8")):
        total += 1
        esperado = fmt(valor(doc, html.unescape(ptr)))
        if html.unescape(txt) != esperado:
            erros += 1
            print("DIFERENTE", pagina, ptr, repr(txt), repr(esperado))
print(f"{total} campos conferidos, {erros} diferentes")
sys.exit(1 if erros else 0)
