"""Métricas de uma execução do benchmark, lidas só dos artefatos gravados pelo SDQE.

Nada é estimado aqui: campo sem artefato fica ``None`` (não medido). Precisão da
rastreabilidade, defeitos reais e falsos positivos/negativos dependem de adjudicação humana:
``folha_adjudicacao`` monta a folha; os campos ``adjudicado_*`` só são preenchidos por ela.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any

COLUNAS = (
    "projeto",
    "cenario",
    "repeticao",
    "status_ciclo",
    "gate_status",
    "gate_codigo",
    "custo_usd",
    "chamadas_ia",
    "tokens_entrada",
    "tokens_saida",
    "tokens_cache_leitura",
    "tokens_cache_criacao",
    "tempo_total_s",
    "tempo_ia_s",
)


def ordem_coluna(k: str) -> tuple[int, str]:
    return (COLUNAS.index(k), k) if k in COLUNAS else (len(COLUNAS), k)


def _ler(p: Path) -> Any:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _runs(proj: Path) -> dict[str, dict[str, Any]]:
    """Última execução de cada comando, com os artefatos lidos."""
    out: dict[str, dict[str, Any]] = {}
    for d in sorted((proj / ".sdqe" / "runs").glob("*")):
        m = _ler(d / "manifest.json")
        if not isinstance(m, dict):
            continue
        arts = {k: _ler(proj / rel) for k, rel in (m.get("artifacts") or {}).items()}
        out[str(m.get("command"))] = {"manifest": m, "artefatos": arts, "dir": d.name}
    return out


def _uso(manifests: list[dict[str, Any]]) -> dict[str, Any]:
    tot: dict[str, Any] = {
        "custo_usd": 0.0,
        "chamadas_ia": 0,
        "tokens_entrada": 0,
        "tokens_saida": 0,
        "tokens_cache_leitura": 0,
        "tokens_cache_criacao": 0,
        "tempo_ia_s": 0.0,
        "por_etapa": {},
    }
    for m in manifests:
        llm = m.get("llm") or {}
        tot["chamadas_ia"] += int(llm.get("calls_made") or 0)
        tot["tempo_ia_s"] += float(llm.get("duration_s") or 0.0)
        tot["custo_usd"] += float(llm.get("cost_usd") or 0.0)
        for t in (llm.get("tokens") or {}).values():
            tot["tokens_entrada"] += int(t.get("input_tokens") or 0)
            tot["tokens_saida"] += int(t.get("output_tokens") or 0)
            tot["tokens_cache_leitura"] += int(t.get("cache_read_tokens") or 0)
            tot["tokens_cache_criacao"] += int(t.get("cache_creation_tokens") or 0)
        for etapa, s in (llm.get("by_step") or {}).items():
            e = tot["por_etapa"].setdefault(
                f"{m.get('command')}:{etapa}", {"custo_usd": 0.0, "chamadas": 0, "duracao_s": 0.0}
            )
            e["custo_usd"] += float(s.get("custo_usd") or 0.0)
            e["chamadas"] += int(s.get("chamadas") or 0)
            e["duracao_s"] += float(s.get("duracao_s") or 0.0)
    tot["custo_usd"] = round(tot["custo_usd"], 6)
    tot["tempo_ia_s"] = round(tot["tempo_ia_s"], 3)
    return tot


def _geracao(g: dict[str, Any] | None) -> dict[str, Any]:
    if not g:
        return {"arquivos_gerados": 0, "arquivos_rejeitados": 0, "testes_planejados": 0}
    files = g.get("files") or []
    return {
        "arquivos_gerados": sum(1 for f in files if f.get("status") == "gerado"),
        "arquivos_rejeitados": sum(1 for f in files if f.get("status") == "rejeitado"),
        "testes_planejados": sum(
            len(c.get("test_names") or []) for f in files for c in f.get("criteria") or []
        ),
        "requisitos_bloqueados_geracao": len(g.get("skipped_blocked") or []),
        "criterios_pulados_geracao": len(g.get("skipped_criteria") or []),
    }


def _execucao(e: dict[str, Any] | None) -> dict[str, Any]:
    if not e:
        return {"testes_executados": 0, "testes_aprovados": 0, "testes_reprovados": 0}
    res = e.get("results") or []
    return {
        "testes_executados": len(res),
        "testes_aprovados": sum(1 for r in res if r.get("outcome") == "passou"),
        "testes_reprovados": sum(1 for r in res if r.get("outcome") == "falhou"),
        "testes_erro": sum(1 for r in res if r.get("outcome") not in ("passou", "falhou")),
        "testes_sem_criterio": sum(1 for r in res if not r.get("criterion_ids")),
    }


def _cobertura(c: dict[str, Any] | None, a: dict[str, Any] | None) -> dict[str, Any]:
    total = len((a or {}).get("criteria_found") or [])
    if not c:
        return {"criterios_total": total, "criterios_cobertos": None}
    crits = [cc for rc in c.get("requirements") or [] for cc in rc.get("criteria") or []]
    cobertos = sum(1 for cc in crits if cc.get("tests"))
    integrais = sum(1 for cc in crits if cc.get("extent") == "integral")
    return {
        "criterios_total": total,
        "criterios_bloqueados": len((a or {}).get("blocked_criteria") or []),
        "criterios_cobertos": cobertos,
        "criterios_cobertura_integral": integrais,
        "cobertura_criterios_pct": round(100 * cobertos / total, 1) if total else None,
        "automatizaveis_total": c.get("automatable_total"),
        "automatizaveis_com_teste": c.get("automatable_with_test"),
        "avaliacao_humana": c.get("human_review"),
    }


def _mutacao(m: dict[str, Any] | None, prefixo: str) -> dict[str, Any]:
    if not m:
        return {f"{prefixo}_score": None}
    return {
        f"{prefixo}_score": m.get("score"),
        f"{prefixo}_mortos": m.get("killed"),
        f"{prefixo}_sobreviventes": m.get("survived"),
        f"{prefixo}_invalidos": m.get("invalid"),
        f"{prefixo}_nao_classificados": m.get("unclassified"),
    }


def _severidade(a: dict[str, Any] | None, sev: str) -> int:
    return sum(1 for x in (a or {}).get("alerts") or [] if x.get("severity") == sev)


def coletar_execucao(base: Path) -> dict[str, Any]:
    ex = _ler(base / "execucao.json") or {}
    runs = _runs(base / "projeto")
    ciclo = runs.get("ciclo", {})
    art = ciclo.get("artefatos", {})
    man = ciclo.get("manifest", {})
    gate = man.get("quality_gate") or {}
    qual = (runs.get("qualificar", {}).get("artefatos") or {}).get("test_quality")
    spec = (runs.get("mutar-spec", {}).get("artefatos") or {}).get("spec_mutation")
    a = art.get("analysis")
    dims = art.get("dimensoes")
    out: dict[str, Any] = {
        "projeto": ex.get("projeto"),
        "cenario": ex.get("cenario"),
        "repeticao": ex.get("repeticao"),
        "sdqe_commit": ex.get("sdqe_commit"),
        "status_ciclo": man.get("status"),
        "etapas": man.get("steps"),
        "gate_status": gate.get("status"),
        "gate_codigo": gate.get("code"),
        "gate_motivos": sorted({r.get("code") for r in gate.get("reasons") or []}),
        "dimensoes_nao_avaliadas": sorted(
            d["id"] for d in (dims or {}).get("dimensions", []) if d["state"] == "nao_avaliada"
        )
        if dims
        else None,
        "revisao_semantica": (a or {}).get("semantic_review"),
        "alertas_critical": _severidade(a, "Critical"),
        "alertas_warning": _severidade(a, "Warning"),
        "obrigacoes": len((a or {}).get("obligations") or []),
        "tempo_total_s": round(sum(p["duracao_s"] for p in ex.get("passos") or []), 3),
        "tempo_ciclo_s": next(
            (p["duracao_s"] for p in ex.get("passos") or [] if p["args"][0] == "ciclo"), None
        ),
        "codigos_saida": {p["args"][0]: p["exit_code"] for p in ex.get("passos") or []},
    }
    out |= _uso([r["manifest"] for r in runs.values()])
    out |= _geracao(art.get("generation"))
    out |= _execucao(art.get("execution"))
    out |= _cobertura(art.get("coverage"), a)
    out |= _mutacao(art.get("mutation"), "mutacao_codigo")
    out |= _mutacao(spec, "mutacao_spec")
    out["qualidade_niveis"] = (qual or {}).get("level_counts")
    out["_testes"] = [
        {
            "test_id": r.get("test_id"),
            "criterios": r.get("criterion_ids"),
            "resultado": r.get("outcome"),
            "mensagem": (r.get("message") or "")[:300],
        }
        for r in (art.get("execution") or {}).get("results") or []
    ]
    out["_bloqueados"] = sorted((a or {}).get("blocked_criteria") or [])
    return out


def achatar(x: dict[str, Any]) -> dict[str, Any]:
    plano: dict[str, Any] = {}
    for k, v in x.items():
        if k.startswith("_") or k == "por_etapa":
            continue
        if isinstance(v, dict):
            for kk, vv in v.items():
                plano[f"{k}.{kk}"] = vv
        elif isinstance(v, list):
            plano[k] = ";".join(map(str, v))
        else:
            plano[k] = v
    for etapa, s in (x.get("por_etapa") or {}).items():
        plano[f"custo_etapa.{etapa}"] = round(s["custo_usd"], 6)
    return plano


NUMERICOS = (
    "custo_usd",
    "chamadas_ia",
    "tokens_entrada",
    "tokens_saida",
    "tempo_total_s",
    "tempo_ia_s",
    "testes_planejados",
    "testes_executados",
    "testes_aprovados",
    "testes_reprovados",
    "criterios_cobertos",
    "cobertura_criterios_pct",
    "mutacao_codigo_score",
    "mutacao_spec_score",
    "criterios_bloqueados",
)


def _jaccard(a: set[str], b: set[str]) -> float:
    return 1.0 if not a and not b else len(a & b) / len(a | b)


def agregar(linhas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grupos: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for x in linhas:
        grupos.setdefault((x["projeto"], x["cenario"]), []).append(x)
    out = []
    for (pid, cen), xs in sorted(grupos.items()):
        g: dict[str, Any] = {"projeto": pid, "cenario": cen, "repeticoes": len(xs)}
        for k in NUMERICOS:
            vals = [float(x[k]) for x in xs if isinstance(x.get(k), (int, float))]
            if vals:
                g[k] = {
                    "media": round(statistics.fmean(vals), 4),
                    "min": min(vals),
                    "max": max(vals),
                    "desvio": round(statistics.pstdev(vals), 4) if len(vals) > 1 else 0.0,
                }
        g["gate_status"] = sorted({str(x.get("gate_status")) for x in xs})
        cobertos = [
            {c for t in x["_testes"] if t["resultado"] == "passou" for c in t["criterios"] or []}
            for x in xs
        ]
        bloq = [set(x["_bloqueados"]) for x in xs]
        pares = [(i, j) for i in range(len(xs)) for j in range(i + 1, len(xs))]
        g["estabilidade"] = {
            "jaccard_criterios_aprovados": round(
                statistics.fmean(_jaccard(cobertos[i], cobertos[j]) for i, j in pares), 3
            )
            if pares
            else None,
            "jaccard_criterios_bloqueados": round(
                statistics.fmean(_jaccard(bloq[i], bloq[j]) for i, j in pares), 3
            )
            if pares
            else None,
            "gate_igual_em_todas": len(g["gate_status"]) == 1,
        }
        out.append(g)
    return out


def folha_adjudicacao(linhas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Uma linha por teste executado: a pessoa marca rastreio e veredito (nada pré-preenchido)."""
    return [
        {
            "projeto": x["projeto"],
            "cenario": x["cenario"],
            "repeticao": x["repeticao"],
            "test_id": t["test_id"],
            "criterios_declarados": ";".join(t["criterios"] or []),
            "resultado": t["resultado"],
            "mensagem": t["mensagem"],
            "rastreio_correto (sim/nao)": "",
            "verifica_o_criterio (sim/parcial/nao)": "",
            "falha_e (defeito_real/falso_positivo/nao_se_aplica)": "",
            "adjudicado_por": "",
        }
        for x in linhas
        for t in x["_testes"]
    ]
