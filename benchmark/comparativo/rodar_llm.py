"""Executor dos participantes com IA (Claude Code CLI isolado, mesmo perfil do SDQE).

POR PADRÃO NÃO CHAMA A IA: lista o plano e a estimativa. Chamadas pagas só com
``--executar`` e depois de autorização humana registrada (BENCHMARK-PROTOCOL.md, seção 9).

Isolamento: o mesmo perfil validado do SDQE (sem ferramentas, sem MCP, sem settings do
usuário, sonda sintética antes de cada chamada), trocando só o prompt de sistema por um texto
neutro igual para todos os participantes. O texto da ferramenta vai na mensagem do usuário
(como uma skill é carregada numa sessão), seguido do documento e do apêndice de saída comum.
A resposta vem num campo de texto único (``resposta``): nada da resposta é reescrito.

Uso (no Windows do Tony, pasta isolada):
    python -m benchmark.comparativo.rodar_llm --externos <pasta> --saida <pasta> \
        --executavel <claude.exe> --participantes claude-sem-skills,spec-auditor \
        --casos G2-001,G2-009 --execucoes 1 [--executar]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from benchmark.comparativo import adaptadores, contrato, prompts, referencia

RAIZ = Path(__file__).resolve().parents[2]
GOLDEN = RAIZ / "golden" / "semantica-v2.json"

SISTEMA_NEUTRO = (
    "Você é um assistente de engenharia de software. Siga as instruções da mensagem do "
    "usuário. Coloque a sua resposta completa, exatamente como a escreveria, no campo "
    "'resposta' do formato pedido."
)


class RespostaLivre(BaseModel):
    resposta: str


def _cli(executavel: str, modelo: str | None) -> Any:
    from sdqe.llm import claude_cli, isolamento  # noqa: PLC0415

    class ClaudeCLIBenchmark(claude_cli.ClaudeCLI):
        """Igual ao ClaudeCLI do SDQE, com o prompt de sistema neutro do benchmark."""

        def _once(self, prompt: str, response_model: Any, rec: Any) -> Any:
            try:
                exe, env = self._prepare(rec)
            except claude_cli.LLMError:
                rec.preventive = True
                raise
            schema = json.dumps(response_model.model_json_schema(), ensure_ascii=False)
            with tempfile.TemporaryDirectory(prefix="bench-llm-") as tmp:
                base = Path(tmp)
                os.chmod(base, 0o700)
                cwd = base / "vazio"
                cwd.mkdir()
                debug = base / "debug.log"
                cmd = [
                    exe,
                    *isolamento.profile_args(
                        schema_json=schema,
                        debug_file=str(debug),
                        model=self.model,
                        system_prompt=SISTEMA_NEUTRO,
                    ),
                ]
                sess = claude_cli._Session(cmd, cwd, env, time.monotonic() + self.timeout_s)
                rec.session_opened = True
                try:
                    return self._converse(sess, debug, prompt, response_model, rec)
                except subprocess.TimeoutExpired as exc:
                    raise claude_cli.LLMError(
                        "cli_tempo_esgotado", f"sem resposta em {self.timeout_s:.0f}s"
                    ) from exc
                finally:
                    sess.kill()

    return ClaudeCLIBenchmark(executable=executavel, model=modelo, timeout_s=600.0, retries=0)


def _chamada_registro(cli: Any) -> dict[str, Any]:
    rec = cli.calls[-1]
    return {
        "ok": rec.ok,
        "erro": rec.error_code,
        "duracao_s": round(rec.duration_s, 2),
        "custo_usd": rec.cost_usd,
        "modelos": {k: vars(v) for k, v in (rec.models or {}).items()},
        "modelo_init": rec.model_init,
        "isolamento": rec.isolation,
        "cli": rec.cli_version,
    }


def _gasto(log: Path) -> float:
    """Custo já gasto nesta pasta de saída (retomada respeita o teto)."""
    if not log.exists():
        return 0.0
    total = 0.0
    for linha in log.read_text("utf-8").splitlines():
        for c in json.loads(linha).get("chamadas", []):
            total += c.get("custo_usd") or 0.0
    return total


def main(argv: list[str] | None = None) -> int:  # noqa: PLR0915 - roteiro linear
    ap = argparse.ArgumentParser()
    ap.add_argument("--externos", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--executavel", default="claude")
    ap.add_argument("--modelo", default="opus")
    ap.add_argument("--participantes", default=",".join(["sdqe", *prompts.ARTEFATOS_A]))
    ap.add_argument("--casos", default="", help="ids separados por vírgula; vazio = todos dev")
    ap.add_argument("--execucoes", type=int, default=1)
    ap.add_argument("--cenario", choices=["A", "B"], default="A")
    ap.add_argument("--executar", action="store_true", help="faz chamadas PAGAS à IA")
    ap.add_argument("--teto-usd", type=float, default=0.0, help="para ao atingir (0 = sem teto)")
    a = ap.parse_args(argv)

    dados = json.loads(GOLDEN.read_text("utf-8"))
    ids = [x for x in a.casos.split(",") if x]
    casos = [
        c for c in dados["cases"] if (c["id"] in ids if ids else c["split"] == "desenvolvimento")
    ]
    if any(c["split"] != "desenvolvimento" for c in casos) and not os.environ.get(
        "BENCH_RESERVADA_LIBERADA"
    ):
        raise SystemExit("divisão reservada bloqueada até os limites da Fase 8 e a adjudicação")
    parts = [p for p in a.participantes.split(",") if p]
    plano = len(casos) * len(parts) * a.execucoes
    print(f"plano: {len(casos)} casos x {len(parts)} participantes x {a.execucoes} = {plano}")
    if not a.executar:
        print("modo planejamento: nenhuma chamada feita (use --executar após autorização)")
        return 0

    from sdqe import golden_v2  # noqa: PLC0415
    from sdqe.llm.claude_cli import ClaudeCLI  # noqa: PLC0415

    g2 = {c.id: c for c in golden_v2.load(GOLDEN).cases}
    a.saida.mkdir(parents=True, exist_ok=True)
    log_path = a.saida / "chamadas.jsonl"
    gasto = _gasto(log_path)
    log = log_path.open("a", encoding="utf-8")
    for n in range(1, a.execucoes + 1):
        for p in parts:
            for caso in casos:
                ref = referencia.de_caso_golden(caso)
                destino = a.saida / "bruto" / p / f"{caso['id']}_r{n}.json"
                if destino.exists():
                    continue  # retomada: nunca repete chamada já paga
                if a.teto_usd and gasto >= a.teto_usd:
                    print(f"teto de US$ {a.teto_usd} atingido (gasto US$ {gasto:.4f}); parando")
                    return 3
                destino.parent.mkdir(parents=True, exist_ok=True)
                t0 = time.monotonic()
                if p == "sdqe":
                    sdqe_cli = ClaudeCLI(executable=a.executavel, model=a.modelo)
                    rep = golden_v2._analyze(g2[caso["id"]], sdqe_cli)
                    bruto: Any = rep.model_dump(mode="json") if rep is not None else None
                    pred = adaptadores.de_sdqe(rep) if rep is not None else None
                    chamadas: list[dict[str, Any]] = [
                        {
                            "custo_usd": c.cost_usd,
                            "ok": c.ok,
                            "erro": c.error_code,
                            "modelos": {k: vars(v) for k, v in (c.models or {}).items()},
                        }
                        for c in sdqe_cli.calls
                    ]
                else:
                    cli = _cli(a.executavel, a.modelo)
                    msg = prompts.usuario(
                        caso["input"]["document"],
                        caso["input"].get("sources") if a.cenario == "B" else None,
                    )
                    sis = prompts.sistema(a.externos, p, a.cenario)
                    texto = (
                        f"# Instruções da ferramenta\n\n{sis}\n\n# Tarefa\n\n{msg}" if sis else msg
                    )
                    try:
                        bruto = cli.ask(texto, RespostaLivre, task=f"bench:{p}").resposta
                    except Exception as exc:  # registra e segue; nada é inventado
                        bruto = {"erro": type(exc).__name__, "detalhe": str(exc)[:500]}
                    pred = adaptadores.de_resposta_llm(p, bruto) if isinstance(bruto, str) else None
                    chamadas = [_chamada_registro(cli)] if cli.calls else []
                registro = {
                    "participante": p,
                    "caso": caso["id"],
                    "execucao": n,
                    "cenario": a.cenario,
                    "duracao_s": round(time.monotonic() - t0, 2),
                    "chamadas": chamadas,
                    "bruto": bruto,
                    "normalizado": pred,
                    "adjudicado": ref["adjudicado"],
                    "normalizacao": contrato.NORMALIZACAO_VERSAO,
                }
                if p == "sdqe" and isinstance(bruto, dict):
                    registro["diagnosticos"] = adaptadores.diagnosticos_sdqe_dict(bruto)
                    registro["obrigacoes"] = adaptadores.obrigacoes_sdqe_dict(bruto)
                destino.write_text(json.dumps(registro, ensure_ascii=False, indent=1), "utf-8")
                log.write(
                    json.dumps(
                        {
                            k: registro[k]
                            for k in ("participante", "caso", "execucao", "duracao_s", "chamadas")
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                log.flush()
                gasto += sum(c.get("custo_usd") or 0.0 for c in chamadas)
                print(f"{p} {caso['id']} r{n}: {registro['duracao_s']}s, gasto US$ {gasto:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
