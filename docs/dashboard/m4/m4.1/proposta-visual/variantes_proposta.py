"""Variantes da proposta v2: documentos reais com os campos citados nos CA-014, CA-027 e CA-028 trocados.

São dados de teste (registrados também em frontend/testes/variantes.ts na implementação), não
registros humanos reais. Uso: python3 -I variantes_proposta.py <demo-python-1.1> <revisao-m1-1.1> <pasta>
"""

import copy
import json
import sys
from pathlib import Path

demo = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
rev = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
out = Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)

# CA-014: reclassificação humana do alerta AL-004 (Warning -> Critical); o state continua Warning.
r = copy.deepcopy(rev)
al = next(it for it in r["indicators"]["specification_quality"]["items"] if it["id"] == "AL-004")
d = al["detail"]
d["unavailable_fields"].remove("reclassification")
d["reclassification"] = {"original": "Warning", "to": "Critical", "by": "pessoa-revisora", "on": "2026-12-05", "origin": "terminal_interativo", "confirmed_by": "pessoa-revisora"}
d["sources"][0]["fields"].append("reclassification")
(out / "variante-reclassificacao.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

# CA-027 e CA-028: revisões de falha (uma usada, uma só histórico) e exceção humana.
v = copy.deepcopy(demo)
itens = v["indicators"]["specification_compliance"]["items"]
c1 = next(it for it in itens if it["id"] == "CA-001")
ev = c1["detail"]["sources"][1]["evidence"]
c1["detail"]["failure_reviews"] = [
    {"evidence": ev, "used_for_state": True, "item": "tests.sdqe.test_sdqe_rf_001::test_ca_001_recusa_reserva_acima_do_estoque", "kind": "teste", "confirmed_origin": "teste", "reviewed_by": "pessoa-revisora", "reviewed_at": "2026-12-06", "valid": True, "invalid_reasons": []},
    {"evidence": ev, "used_for_state": False, "item": "tests.sdqe.test_sdqe_rf_001::test_ca_001_recusa_reserva_acima_do_estoque", "kind": "teste", "confirmed_origin": "codigo", "reviewed_by": "pessoa-revisora", "reviewed_at": "2026-12-01", "valid": False, "invalid_reasons": ["desatualizado"]},
]
c2 = next(it for it in itens if it["id"] == "CA-002")
c2["detail"]["exception"] = True
(out / "variante-historico-excecao.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
print("ok")
