"""Estimativa de custo das rodadas com IA (nenhuma chamada é feita aqui).

Entrada medida: tamanho real dos prompts (sistema + usuário) de cada participante em cada caso.
Hipóteses declaradas (ajustáveis por argumento): caracteres por token, tokens de saída por
chamada, sobrecarga fixa do Claude Code CLI por chamada, preço do modelo. O custo do SDQE vem
da última medição real (rodada 4, 05/12: US$ 2,4981 em 33 casos, Opus 5.5).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from benchmark.comparativo import prompts

RAIZ = Path(__file__).resolve().parents[2]
SDQE_USD_POR_CASO = 2.4981 / 33  # medição real, rodada 4 (evidence/m7e)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--externos", type=Path, required=True)
    ap.add_argument("--chars-por-token", type=float, default=3.3)
    ap.add_argument("--saida-tokens", type=int, default=4000, help="saída+raciocínio por chamada")
    ap.add_argument(
        "--sobrecarga-tokens", type=int, default=6000, help="sistema do CLI por chamada"
    )
    ap.add_argument("--preco-entrada", type=float, default=4.0, help="US$/M tokens (Opus 5.5)")
    ap.add_argument("--preco-saida", type=float, default=20.0)
    ap.add_argument("--execucoes", type=int, default=3)
    ap.add_argument("--casos", type=int, default=0, help="0 = casos de desenvolvimento do Golden")
    a = ap.parse_args(argv)

    dados = json.loads((RAIZ / "golden" / "semantica-v2.json").read_text("utf-8"))
    docs = [c for c in dados["cases"] if c["split"] == "desenvolvimento"]
    n = a.casos or len(docs)
    media_user = sum(
        len(prompts.usuario(c["input"]["document"], c["input"].get("sources"))) for c in docs
    ) / len(docs)
    linhas = []
    total = 0.0
    for p in prompts.ARTEFATOS_A:
        sis = len(prompts.sistema(a.externos, p, "A"))
        tin = (sis + media_user) / a.chars_por_token + a.sobrecarga_tokens
        usd = tin * a.preco_entrada / 1e6 + a.saida_tokens * a.preco_saida / 1e6
        sub = usd * n * a.execucoes
        total += sub
        linhas.append((p, round(sis / a.chars_por_token), round(tin), round(usd, 4), round(sub, 2)))
    sdqe = SDQE_USD_POR_CASO * n * a.execucoes
    total += sdqe
    print(
        f"casos={n} execucoes={a.execucoes} chars/token={a.chars_por_token} "
        f"saida={a.saida_tokens} sobrecarga={a.sobrecarga_tokens}"
    )
    print(
        "participante | tokens do texto da ferramenta | entrada/chamada | US$/chamada | US$ total"
    )
    for linha in linhas:
        print(" | ".join(str(x) for x in linha))
    print(f"sdqe (medido) | - | - | {SDQE_USD_POR_CASO:.4f} | {sdqe:.2f}")
    print("openspec, spec-auditor-lint, sdqe-sem-ia | determinísticos | 0")
    print(f"TOTAL US$ {total:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
