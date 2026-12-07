"""Geração local do dashboard (M5, ``sdqe painel`` e ``--painel``).

Monta o painel estático do frontend a partir do documento ``indicators.v1`` sem refazer nenhuma
análise: lê o documento (ou o calcula dos artefatos já gravados, com a mesma rotina de
``sdqe indicadores``), valida contra o contrato e a integridade, confere os arquivos estáticos
empacotados e grava a pasta de forma atômica. Nunca muda indicadores, o Quality Gate nem
``.sdqe/runs``, e não faz requisição de rede (D-DASH-03 a D-DASH-08).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from sdqe import __version__
from sdqe.contracts.indicators import IndicatorsDocument, dump, rule_violations
from sdqe.indicadores import calcular, canonical_json, verificar
from sdqe.intake.aplicacao import read_spec
from sdqe.project import ConfigError, Project, input_versions

ESTATICO = Path(__file__).resolve().parent / "estatico"
MANIFESTO = "MANIFESTO.json"
DOCUMENTO_PADRAO = Path(".sdqe") / "indicadores" / "indicators.v1.json"
SAIDA_PADRAO = Path(".sdqe") / "painel"
AVISO = (
    "O dashboard contém textos da especificação, do código e dos testes do projeto; "
    "revise antes de compartilhar."
)
SEM_GATE = "não disponível no documento"


@dataclass
class Resultado:
    """Resultado da geração. ``generated`` false = nada foi gravado na saída."""

    generated: bool = False
    dashboard: Path | None = None
    document: Path | None = None
    reference: str | None = None
    reference_run_id: str | None = None
    quality_gate_status: str | None = None
    data_origin: str | None = None
    problems: list[str] = field(default_factory=list)
    motivo: str | None = None
    recalculado: bool = False

    def linhas(self) -> list[str]:
        if not self.generated:
            return [*self.problems, f"Dashboard não gerado: {self.motivo}"]
        nota = (
            ["Documento de indicadores anterior à última execução: calculado de novo"]
            if self.recalculado
            else []
        )
        return [
            *nota,
            "Dashboard gerado",
            f"Abra no navegador: {self.dashboard}",
            AVISO,
            f"Quality Gate: {self.quality_gate_status or SEM_GATE}",
            f"Referência: {self.reference}",
            f"Origem dos dados: {self.data_origin}",
            f"Documento: {self.document}",
        ]

    def como_json(self) -> dict[str, Any]:
        return {
            "dashboard": str(self.dashboard) if self.dashboard else None,
            "document": str(self.document) if self.document else None,
            "reference_run_id": self.reference_run_id,
            "quality_gate_status": self.quality_gate_status,
            "data_origin": self.data_origin,
            "generated": self.generated,
            "problems": list(self.problems),
        }


def json_seguro(valor: Any) -> str:
    """JSON sem nada que feche um ``<script>`` nem quebre o JavaScript (como dados.mjs)."""
    texto = json.dumps(valor, ensure_ascii=False, separators=(",", ":"))
    for de, para in (
        ("<", "\\u003c"),
        (">", "\\u003e"),
        ("&", "\\u0026"),
        (" ", "\\u2028"),
        (" ", "\\u2029"),
    ):
        texto = texto.replace(de, para)
    return texto


def conteudo_dados(doc: dict[str, Any]) -> str:
    return f"window.SDQE_INDICADORES = Object.freeze({json_seguro(doc)});\n"


def calcular_documento(root: Path) -> tuple[dict[str, Any], list[str], list[str]]:
    """Documento das execuções gravadas, como ``sdqe indicadores`` (só lê artefatos).

    Devolve (documento, problemas de contrato e integridade, avisos).
    """
    avisos: list[str] = []
    reference: dict[str, str | None] | None = None
    spec_ids: set[str] | None = None
    origin: str | None = None
    try:
        project = Project.load(root)
        spec = read_spec(project).document
        inputs = input_versions(project, spec.sha256).model_dump()
        reference = {k: v for k, v in inputs.items() if k.endswith("_sha256")}
        spec_ids = {c.id for _, c in spec.all_criteria()} | {r.id for r in spec.requirements}
        origin = project.config.data_origin
    except (ConfigError, OSError):
        avisos.append("Aviso: arquivos do projeto inacessíveis; referência = último ciclo gravado")
    result = calcular(
        root.resolve(), reference=reference, spec_ids=spec_ids, data_origin=origin,
        generator_version=__version__,
    )  # fmt: skip
    data = dump(result)
    problems = [f"documento_invalido {p}: {m}" for p, m in rule_violations(data)]
    problems += [v.line() for v in verificar(data, root.resolve())]
    return data, problems, avisos


def validar_documento(data: Any, root: Path) -> list[str]:
    """Schema, regras do contrato e integridade, nas linhas de ``sdqe indicadores --verificar``."""
    try:
        IndicatorsDocument.model_validate(data)
    except ValidationError as exc:
        e = exc.errors()[0]
        return [f"documento_invalido /{'/'.join(str(p) for p in e['loc'])}: {e['msg']}"]
    rules = [f"documento_invalido {p}: {m}" for p, m in rule_violations(data)]
    if rules:
        return rules
    return [v.line() for v in verificar(data, root.resolve())]


def conferir_estatico(estatico: Path) -> list[str]:
    """Arquivos estáticos contra o manifesto (D-M5-02)."""
    try:
        man = json.loads((estatico / MANIFESTO).read_text(encoding="utf-8"))
        arquivos: dict[str, str] = man["arquivos"]
    except (OSError, ValueError, KeyError, TypeError):
        return [f"estatico_divergente {MANIFESTO}: manifesto ausente ou ilegível em {estatico}"]
    out = []
    for rel, esperado in sorted(arquivos.items()):
        p = estatico / rel
        if not p.is_file():
            out.append(f"estatico_divergente {rel}: arquivo ausente")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != esperado:
            out.append(f"estatico_divergente {rel}: sha256 diferente do manifesto")
    return out


def _gravar(saida: Path, estatico: Path, doc: dict[str, Any]) -> None:
    """Grava numa pasta temporária ao lado e só troca no fim (RF-004, CA-014)."""
    saida.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".{saida.name}.novo-", dir=saida.parent))
    antiga: Path | None = None
    try:
        destino = tmp / "painel"
        shutil.copytree(estatico, destino, ignore=shutil.ignore_patterns(MANIFESTO))
        (destino / "dados.js").write_text(conteudo_dados(doc), encoding="utf-8")
        if saida.exists():
            antiga = saida.parent / f".{saida.name}.antiga-{tmp.name}"
            saida.rename(antiga)
        destino.rename(saida)
    except OSError:
        if antiga is not None and not saida.exists():
            antiga.rename(saida)
        raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if antiga is not None and saida.exists():
            shutil.rmtree(antiga, ignore_errors=True)


def _resumo(res: Resultado, doc: dict[str, Any]) -> None:
    gate = ((doc.get("indicators") or {}).get("quality_gate") or {}).get("gate")
    res.quality_gate_status = gate.get("status") if isinstance(gate, dict) else None
    ref = doc.get("reference") or {}
    res.reference_run_id = ref.get("run_id")
    res.reference = ref.get("run_id") or f"{ref.get('source')} (entradas atuais do projeto)"
    origem = (doc.get("project") or {}).get("data_origin")
    res.data_origin = origem or "nao_declarada"


def _documento_atrasado(root: Path, padrao: Path) -> bool:
    """True quando há execução gravada mais nova que todas as do documento padrão."""
    pasta = root / ".sdqe" / "runs"
    gravadas = sorted(p.name for p in pasta.iterdir() if p.is_dir()) if pasta.is_dir() else []
    if not gravadas:
        return False
    try:
        doc = json.loads(padrao.read_text(encoding="utf-8"))
        usadas = [str(r.get("run_id")) for r in doc.get("runs") or [] if isinstance(r, dict)]
    except (OSError, ValueError, AttributeError):
        return False  # documento ilegível: a validação abaixo diz por quê
    return not usadas or gravadas[-1] > max(usadas)


def gerar(
    root: Path,
    *,
    dados: Path | None = None,
    saida: Path | None = None,
    estatico: Path = ESTATICO,
    recalcular: bool = False,
) -> Resultado:
    """Função única da geração (``sdqe painel`` e ``--painel``, CA-019).

    ``recalcular``: calcula o documento das execuções mesmo havendo o arquivo padrão (D-M5-05).
    """
    root = root.resolve()
    res = Resultado()
    saida = (saida or root / SAIDA_PADRAO).resolve()
    padrao = root / DOCUMENTO_PADRAO
    doc: Any
    if dados is None and padrao.is_file() and not recalcular and _documento_atrasado(root, padrao):
        # achado no PricePulse S7: um documento gravado antes de execuções novas mostrava os
        # dados velhos sem aviso. Ele é derivado das execuções, então é calculado de novo.
        recalcular = True
        res.recalculado = True
    if dados is not None or (padrao.is_file() and not recalcular):
        res.document = (dados or padrao).resolve()
        try:
            doc = json.loads(res.document.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            res.problems.append(f"documento_ilegivel {res.document}: {exc}")
            res.motivo = "documento de indicadores ilegível"
            return res
        res.problems += validar_documento(doc, root)
    else:
        runs = root / ".sdqe" / "runs"
        if not runs.is_dir() or not any(runs.iterdir()):
            res.problems.append(f"sem_execucoes {runs}: nenhuma execução gravada")
            res.motivo = "não há documento de indicadores nem execuções para calcular"
            return res
        doc, problems, _ = calcular_documento(root)
        res.problems += problems
        if not problems:
            # D-M5-04: grava o documento calculado só depois de validado
            padrao.parent.mkdir(parents=True, exist_ok=True)
            padrao.write_text(canonical_json(doc), encoding="utf-8")
            res.document = padrao
    if res.problems:
        res.motivo = "documento de indicadores inválido ou com violação de integridade"
        return res
    res.problems += conferir_estatico(estatico)
    if res.problems:
        res.motivo = "arquivos estáticos do painel diferentes do manifesto"
        return res
    try:
        _gravar(saida, estatico, doc)
    except OSError as exc:
        res.problems.append(f"saida_nao_gravavel {saida}: {exc}")
        res.motivo = "a pasta de saída não pôde ser gravada"
        return res
    res.generated = True
    res.dashboard = saida / "index.html"
    _resumo(res, doc)
    return res
