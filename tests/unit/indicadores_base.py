"""Construtor de pastas ``.sdqe/runs`` sintéticas para os testes da camada de indicadores."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

HASHES = [
    "spec_sha256",
    "app_sha256",
    "tests_sha256",
    "prd_sha256",
    "config_sha256",
    "approvals_sha256",
    "test_approvals_sha256",
    "suite_approval_sha256",
    "manual_results_sha256",
    "failure_reviews_sha256",
    "equivalences_sha256",
    "spec_equivalences_sha256",
    "traceability_sha256",
    "spec_mutants_sha256",
    "prd_decisions_sha256",
]
NULLABLE = {"prd_sha256", "prd_decisions_sha256"}


def ref_inputs(**over: str | None) -> dict[str, str | None]:
    base: dict[str, str | None] = {h: (None if h in NULLABLE else f"{h[:-7]}-v1") for h in HASHES}
    base.update(over)
    return base


TEST_FILES = {"tests/t.py": "f1", "tests/u.py": "f2"}


def files_tree(files: dict[str, str]) -> str:
    """tests_sha256 de uma lista test_files (mesma regra de ``tree_hash``)."""
    h = hashlib.sha256()
    for path, sha in files.items():
        h.update(path.encode())
        h.update(b"\0")
        h.update(bytes.fromhex(sha))
    return h.hexdigest()


def files_inputs(files: dict[str, str] | None = None, **over: str | None) -> dict[str, str | None]:
    """Hashes de referência com tests_sha256 coerente com ``files`` (RF-009)."""
    return ref_inputs(tests_sha256=files_tree(files or TEST_FILES), **over)


T0 = datetime(2026, 12, 4, 10, 0, 0, tzinfo=UTC)


def _env(kind: str, version: str = "1.0") -> dict[str, Any]:
    return {"schema_version": version, "kind": kind, "generated_at": "2026-12-04T10:00:00Z"}


def analysis(
    criteria: list[str],
    *,
    alerts: list[dict[str, Any]] | None = None,
    blocked: list[str] | None = None,
    semantic: str = "executada",
    requirements: list[str] | None = None,
) -> dict[str, Any]:
    return {
        **_env("analysis"),
        "spec_path": "spec/requisitos.md",
        "spec_sha256": "spec-v1",
        "requirements_found": requirements or ["RF-001"],
        "criteria_found": criteria,
        "alerts": alerts or [],
        "blocked_requirements": [],
        "blocked_criteria": blocked or [],
        "semantic_review": semantic,
    }


def alert(
    severity: str, criterion: str | None = None, line: int | None = None, req: str | None = None
) -> dict[str, Any]:
    return {
        "id": f"AL-{severity}-{criterion}",
        "severity": severity,
        "code": "termo_vago",
        "message": "m",
        "location": {"line": line, "requirement_id": req, "criterion_id": criterion},
        "source": "semantica",
    }


def prd_analysis(
    pending: list[str] | None = None, premature: list[str] | None = None
) -> dict[str, Any]:
    return {
        **_env("prd_analysis"),
        "prd_path": "prd.md",
        "prd_sha256": "p",
        "decisions_path": None,
        "rules": [],
        "questions": [],
        "ready_rules": [],
        "pending_rules": pending or [],
        "premature_spec": premature or [],
        "semantic_review": "executada",
    }


def tresult(tid: str, outcome: str = "passou", crit: list[str] | None = None) -> dict[str, Any]:
    return {
        "test_id": tid,
        "name": tid,
        "file": None,
        "outcome": outcome,
        "message": None if outcome == "passou" else "falhou",
        "criterion_ids": crit if crit is not None else [tid.split("::", maxsplit=1)[0]],
    }


def execution(results: list[dict[str, Any]]) -> dict[str, Any]:
    ok = bool(results) and all(r["outcome"] == "passou" for r in results)
    return {
        **_env("execution"),
        "adapter": "python-pytest",
        "command": ["pytest"],
        "exit_code": 0 if ok else 1,
        "results": results,
        "global_success": ok,
    }


def crit(
    cid: str,
    status: str = "coberto",
    *,
    origin: str | None = "experimental",
    outcomes: list[str] | None = None,
    kind: str = "automatico",
    manual: dict[str, Any] | None = None,
) -> dict[str, Any]:
    outs = (
        outcomes if outcomes is not None else (["passou"] if status.startswith("coberto") else [])
    )
    return {
        "criterion_id": cid,
        "text": f"texto {cid}",
        "status": status,
        "tests": [tresult(f"{cid}::t{i}", o, [cid]) for i, o in enumerate(outs)],
        "kind": kind,
        "origin": origin if outs else None,
        "manual_result": manual,
    }


def coverage(
    criteria: list[dict[str, Any]],
    *,
    measured: bool | None = True,
    failures: list[dict[str, Any]] | None = None,
    suite: str = "experimental",
) -> dict[str, Any]:
    data: dict[str, Any] = {
        **_env("coverage"),
        "spec_sha256": "spec-v1",
        "requirements": [{"requirement_id": "RF-001", "title": "t", "criteria": criteria}],
        "automatable_total": 0,
        "automatable_with_test": 0,
        "human_review": 0,
        "blocked": 0,
        "uncovered_criteria": [c["criterion_id"] for c in criteria if c["status"] == "sem_teste"],
        "summary": "s",
        "failures": failures or [],
        "suite": suite,
    }
    if measured is not None:
        data["measured"] = measured
    return data


def failure(
    cid: str, item: str, origin: str = "codigo", kind: str = "automatico"
) -> dict[str, Any]:
    return {
        "criterion_id": cid,
        "kind": kind,
        "item": item,
        "origin": origin,
        "basis": "b",
        "recheck": [],
    }


def human_records(
    reviews: list[dict[str, Any]] | None = None, links: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    return {
        **_env("human_records"),
        "failure_reviews": reviews or [],
        "failure_reviews_sha256": "failure_reviews-v1",
        "traceability": links or [],
        "traceability_sha256": "traceability-v1",
    }


def review(cid: str, item: str, origin: str, *, valid: bool = True) -> dict[str, Any]:
    return {
        "criterion_id": cid,
        "item": item,
        "kind": "automatico",
        "confirmed_origin": origin,
        "reason": "r",
        "reviewed_by": "Tony",
        "reviewed_at": "2026-12-04T09:00:00+00:00",
        "criterion_sha256": "c",
        "item_sha256": "i",
        "app_sha256": "a",
        "valid": valid,
        "invalid_reasons": [] if valid else ["teste_alterado"],
    }


def link(
    test: str,
    cid: str,
    origin: str = "pessoa",
    cov: str = "completa",
    *,
    invalid: list[str] | None = None,
    test_file: str | None = "tests/t.py",
    test_sha: str | None = "f1",
) -> dict[str, Any]:
    """Entrada de rastreabilidade conferida pelo ciclo (RF-009)."""
    return {
        "test": test,
        "criteria": [cid],
        "origin": origin,
        "author": "Tony",
        "coverage": {cid: cov},
        "test_file": test_file,
        "test_sha256": test_sha,
        "criteria_sha256": {cid: "c"},
        "valid": not invalid,
        "invalid_reasons": invalid or [],
    }


def _mutant(i: int, status: str | None) -> dict[str, Any]:
    return {
        "id": f"M{i}",
        "family": "comparador",
        "file": "app/x.py",
        "line": i + 1,
        "column": 1,
        "original": "<",
        "replacement": "<=",
        "status": status,
        "evidence": "e",
        "killing_tests": ["t"] if status == "Killed" else [],
        "equivalence_justification": "pessoa" if status == "Equivalent" else None,
    }


def statuses(**counts: int) -> list[str | None]:
    names = {
        "killed": "Killed",
        "survived": "Survived",
        "invalid": "Invalid",
        "equivalent": "Equivalent",
        "indeterminate": "Indeterminado",
        "not_measured": "Não medido",
        "unclassified": None,
    }
    out: list[str | None] = []
    for k, n in counts.items():
        out += [names[k]] * n
    return out


def mutation(
    sts: list[str | None],
    *,
    originals_intact: bool = True,
    suite: str | None = "oficial",
    score: float | str | None = "auto",
    version: str = "1.1",
) -> dict[str, Any]:
    k = sts.count("Killed")
    s = sts.count("Survived")
    data: dict[str, Any] = {
        **_env("mutation", version),
        "reference_passed": True,
        "mutants": [_mutant(i, st) for i, st in enumerate(sts)],
        "killed": k,
        "survived": s,
        "invalid": sts.count("Invalid"),
        "equivalent": sts.count("Equivalent"),
        "unclassified": sts.count(None),
        "score": (round(k / (k + s) * 100, 1) if k + s else None) if score == "auto" else score,
        "score_display": "x",
        "originals_intact": originals_intact,
    }
    if version == "1.1":
        data.update({"suite": suite, "tests_sha256": "tests-v1", "source_sha256": "app-v1"})
    return data


def spec_mutation(
    sts: list[str | None],
    *,
    suite: str = "oficial",
    claims: dict[int, str] | None = None,
    legacy: bool = False,
) -> dict[str, Any]:
    claims = claims or {}
    mutants = []
    for i, st in enumerate(sts):
        mutants.append(
            {
                "mutant": {
                    "id": f"SM-CA-001-{i:04d}",
                    "requirement_id": "RF-001",
                    "criterion_id": "CA-001",
                    "operator": "relacional",
                    "original_text": "a",
                    "mutated_text": f"b{i}",
                },
                "mutated_spec_sha256": "m",
                "implementation_origin": "arquivo",
                "status": st,
                "invalid_reason": "sem_implementacao" if st == "Invalid" else None,
                "evidence": "e",
                "killing_tests": ["t"] if st == "Killed" else [],
                "equivalence_justification": "pessoa" if st == "Equivalent" else None,
                "ai_equivalence_claim": claims.get(i),
            }
        )
    k, s = sts.count("Killed"), sts.count("Survived")
    data: dict[str, Any] = {
        **_env("spec_mutation"),
        "spec_sha256": "spec-v1",
        "tests_sha256": "tests-v1",
        "source_sha256": "app-v1",
        "suite": suite,
        "suite_note": "n",
        "max_per_requirement": 5,
        "baseline_passed": [],
        "baseline_not_passed": [],
        "mutants": mutants,
        "killed": k,
        "survived": s,
        "invalid": sts.count("Invalid"),
        "equivalent": sts.count("Equivalent"),
        "indeterminate": sts.count("Indeterminado"),
        "not_measured": sts.count("Não medido"),
        "unclassified": sts.count(None),
        "score": round(k / (k + s) * 100, 1) if k + s else None,
        "score_display": "x",
        "originals_intact": True,
    }
    if legacy:
        del data["indeterminate"]
        del data["not_measured"]
    return data


def tq_report(tests: list[tuple[str, list[str], str | None]]) -> dict[str, Any]:
    return {
        "kind": "test_quality",
        "repetitions": 2,
        "suite": "experimental",
        "tests": [
            {
                "test_id": tid,
                "file": "tests/t.py",
                "criterion_ids": [tid.split("::")[0]],
                "level": "passou",
                "defects": [{"code": d, "detail": "x"} for d in defects],
                "file_sha256": sha,
            }
            for tid, defects, sha in tests
        ],
        "criteria": [],
        "level_counts": {},
    }


def impact(removed: list[str]) -> dict[str, Any]:
    return {
        **_env("impact"),
        "previous": {"spec_path": "s", "spec_sha256": "old"},
        "current": {"spec_path": "s", "spec_sha256": "spec-v1"},
        "requirements": [],
        "criteria": [
            {"criterion_id": c, "requirement_id": "RF-001", "change": "removido"} for c in removed
        ],
        "tests_to_review": [],
        "unchanged": False,
    }


class Runs:
    """Grava execuções em ``root/.sdqe/runs`` com manifest e artefatos crus (JSON)."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.n = 0

    def run(
        self,
        command: str,
        artifacts: dict[str, Any],
        *,
        status: str = "completa",
        inputs: dict[str, str | None] | None = None,
        steps: dict[str, str] | None = None,
        version: str = "0.1.3",
        gate: dict[str, Any] | str | None = "auto",
        data_origin: str | None = "simulado",
        test_files: dict[str, str] | None = None,
        artifact_hashes: bool = True,
    ) -> str:
        self.n += 1
        run_id = f"20261204T10{self.n:02d}00Z-{self.n:06x}"
        d = self.root / ".sdqe" / "runs" / run_id
        d.mkdir(parents=True)
        for name, content in artifacts.items():
            text = content if isinstance(content, str) else json.dumps(content)
            (d / f"{name}.json").write_text(text, encoding="utf-8")
        inp = {"spec_path": "spec/requisitos.md", **(inputs or ref_inputs())}
        if version != "0.1.3":
            inp = {
                k: v
                for k, v in inp.items()
                if k in {"spec_path", "spec_sha256", "app_sha256", "tests_sha256", "prd_sha256"}
            }
        manifest: dict[str, Any] = {
            **_env("run", "1.1" if version == "0.1.3" else "1.0"),
            "run_id": run_id,
            "sdqe_version": version,
            "command": command,
            "status": status,
            "inputs": inp,
            "steps": steps or {name: "ok" for name in artifacts},
            "artifacts": {n: f".sdqe/runs/{run_id}/{n}.json" for n in artifacts},
            "finished_at": (T0 + timedelta(minutes=self.n)).isoformat().replace("+00:00", "Z"),
        }
        if test_files is not None:
            inp["test_files"] = [{"path": p, "sha256": h} for p, h in test_files.items()]
        if version == "0.1.3" and artifact_hashes:
            manifest["artifact_sha256"] = {
                n: hashlib.sha256((d / f"{n}.json").read_bytes()).hexdigest() for n in artifacts
            }
        if version == "0.1.3":
            manifest["data_origin"] = data_origin or "nao_declarada"
            if gate == "auto":
                incomplete = status == "incompleta"
                manifest["quality_gate"] = {
                    "code": 2 if incomplete else 0,
                    "status": "incompleto" if incomplete else "aprovado",
                    "profile": "padrao",
                    "reasons": (
                        [
                            {
                                "code": "etapa_incompleta",
                                "artifact": "manifest.json",
                                "items": ["execution"],
                            }
                        ]
                        if incomplete
                        else []
                    ),
                }
            elif gate is not None:
                manifest["quality_gate"] = gate
        (d / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return run_id

    def cycle(
        self,
        cov_criteria: list[dict[str, Any]] | None = None,
        *,
        results: list[dict[str, Any]] | None = None,
        records: dict[str, Any] | None = None,
        extra: dict[str, Any] | None = None,
        **kw: Any,
    ) -> str:
        cov_criteria = cov_criteria if cov_criteria is not None else [crit("CA-001")]
        res = results
        if res is None:
            res = [t for c in cov_criteria for t in c["tests"]]
        arts: dict[str, Any] = {
            "analysis": analysis([c["criterion_id"] for c in cov_criteria]),
            "execution": execution(res),
            "coverage": coverage(cov_criteria),
            "registros_humanos": records or human_records(),
        }
        arts.update(extra or {})
        return self.run("ciclo", arts, **kw)
