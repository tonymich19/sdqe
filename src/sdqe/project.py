"""Configuração do projeto avaliado, confinamento de caminhos e identificação de versões.

Escolhas de implementação:

* Cada aplicação tem um ``sdqe.json`` na raiz. A raiz é o limite do projeto (RNF02):
  todo caminho configurado é resolvido e precisa ficar dentro dela.
* Versões (RNF04) são hashes SHA-256 do documento de requisitos, do código da
  aplicação (``source_paths``) e dos testes (``test_paths``), mais o commit git quando houver.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from sdqe.adapters.command import CommandConfig
from sdqe.contracts import InputVersions
from sdqe.contracts.hashing import (
    IGNORED_DIRS,
    file_hashes,
    iter_files,
    tree_hash,
    tree_hash_pairs,
)
from sdqe.contracts.models import FileHash
from sdqe.contracts.spec_mutation import SpecMutationConfig
from sdqe.intake.classificacao import DOCUMENT_TYPES
from sdqe.intake.fontes import SourceDecl, SourceError, register_sources
from sdqe.llm.isolamento import IsolationConfigError, build_env

CONFIG_NAME = "sdqe.json"
FAILURE_REVIEWS = ".sdqe/revisoes-falhas.json"
TEST_APPROVALS = ".sdqe/testes-aprovados.json"


__all__ = ["IGNORED_DIRS", "iter_files", "tree_hash"]  # reexportados (N-08)


class ConfigError(Exception):
    pass


class MutationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    timeout_s: float = Field(default=120, gt=0)
    max_mutants: int | None = Field(default=None, ge=1)
    equivalences: str = ".sdqe/equivalencias.json"


class ReviewConfig(BaseModel):
    """Revisor independente das decisões sensíveis (0.2.0, HUM-013)."""

    model_config = ConfigDict(extra="forbid")
    ativa: bool = True
    max_chamadas: int = Field(default=20, ge=0, le=200)


class LLMConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: str | None = Field(
        default=None, description="ausente: modelo padrão da conta; o efetivo é registrado"
    )
    timeout_s: float = Field(default=300, gt=0)
    executable: str = Field(
        default="claude", description="Claude CLI a usar (nome no PATH ou caminho absoluto)"
    )
    revisao: ReviewConfig = Field(default_factory=ReviewConfig)
    env_extra: list[str] = Field(
        default_factory=list,
        description="variáveis de autenticação ou rede repassadas ao Claude CLI (só nomes "
        "aceitos pelo isolamento, ex.: ANTHROPIC_BASE_URL)",
    )

    @model_validator(mode="after")
    def _env_extra_permitidas(self) -> LLMConfig:
        try:
            build_env({}, self.env_extra)
        except IsolationConfigError as exc:
            raise ValueError(str(exc)) from exc
        return self


class PrdConfig(BaseModel):
    """PRD do time de produto e onde ficam as respostas às dúvidas (etapas 1 e 2)."""

    model_config = ConfigDict(extra="forbid")
    path: str = Field(description="PRD em Markdown com regras '## RN-001 — Título'")
    decisions: str | None = Field(
        default=None, description="decisões vinculadas '## DEC-001 — Título' (opcional)"
    )
    questions: str = Field(
        default="sdqe-prd-perguntas.json",
        description="perguntas já feitas; versione junto com o PRD para manter os IDs",
    )


class ApprovalConfig(BaseModel):
    """Aprovação humana da classificação automático/manual (etapa 6)."""

    model_config = ConfigDict(extra="forbid")
    file: str = "sdqe-aprovacoes.json"
    approvers: list[str] = Field(
        default_factory=list, description="pessoas designadas; vazio = qualquer nome informado"
    )


RiskEvidence = Literal[
    "testes_passaram",
    "testes_oficiais",
    "sem_excecao_humana",
    "execucao_manual",
    "assercoes_revisadas",
    "mutation_score_min",
]


class RiskPolicy(BaseModel):
    """P2 (D-P2-07): evidências que um nível de risco exige. Nada ligado por padrão."""

    model_config = ConfigDict(extra="forbid")
    testes_passaram: bool = False
    testes_oficiais: bool = False
    sem_excecao_humana: bool = False
    execucao_manual: bool = False
    assercoes_revisadas: bool = False
    mutation_score_min: float | None = Field(default=None, ge=0, le=100)
    # Permissão declarada pela pessoa, não evidência (D-P2-09, Art. IX).
    autonomia: bool = False

    def required(self) -> list[str]:
        flags = [
            k
            for k in (
                "testes_passaram",
                "testes_oficiais",
                "sem_excecao_humana",
                "execucao_manual",
                "assercoes_revisadas",
            )
            if getattr(self, k)
        ]
        if self.mutation_score_min is not None:
            flags.append("mutation_score_min")
        return sorted(flags)


class RiskConfig(BaseModel):
    """P2 (D-P2-06): risco declarado por pessoa. O SDQE não sugere nível nem valor."""

    model_config = ConfigDict(extra="forbid")
    levels: list[str] = Field(min_length=1)
    requirements: dict[str, str] = Field(default_factory=dict)
    policy: dict[str, RiskPolicy] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _known_levels(self) -> RiskConfig:
        if len(set(self.levels)) != len(self.levels):
            raise ValueError("risk.levels tem nível repetido")
        bad = sorted({v for v in self.requirements.values() if v not in self.levels})
        bad += sorted(k for k in self.policy if k not in self.levels)
        if bad:
            raise ValueError(f"risk: nível não declarado em levels: {', '.join(bad)}")
        return self


class TestSpecConfig(BaseModel):
    """P1 — Test Specification (Art. III): arquivos e trava opcional da geração (D-TS-02/04)."""

    model_config = ConfigDict(extra="forbid")
    file: str = Field(default="sdqe-test-spec.json", description="fonte editável e versionada")
    approvals_file: str = "sdqe-test-spec-aprovacoes.json"
    markdown: str = Field(default="test-spec/TEST-SPEC.md", description="leitura; refeito")
    exigir_aprovacao: bool = Field(
        default=False,
        description="true: só critério com Test Spec aprovada por pessoa recebe teste gerado",
    )


class PainelConfig(BaseModel):
    """M5 (D-DASH-06): geração do dashboard ao fim de ciclo, analisar, mutar e mutar-spec."""

    model_config = ConfigDict(extra="forbid")
    gerar_ao_final: bool = Field(
        default=False, description="true: gera o dashboard ao fim do comando (padrão: não gera)"
    )
    saida: str = Field(default=".sdqe/painel", description="pasta do dashboard, relativa à raiz")


class ProjectConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1.0"] = "1.0"
    spec: str
    adapter: str
    source_paths: list[str] = Field(min_length=1)
    generated_tests_dir: str
    test_paths: list[str] | None = None
    app_context: str | None = None
    executable: str | None = None
    timeout_s: float = Field(default=300, gt=0)
    mutation: MutationConfig = MutationConfig()
    spec_mutation: SpecMutationConfig = SpecMutationConfig()
    llm: LLMConfig = LLMConfig()
    command: CommandConfig | None = None
    prd: PrdConfig | None = None
    approval: ApprovalConfig | None = None
    test_spec: TestSpecConfig = Field(default_factory=TestSpecConfig)
    manual_tests_dir: str = "testes-manuais"
    # Configuração de execução de um roteiro manual (ex.: papel, navegador), por critério.
    # Vale só para o teste: entra no roteiro, nunca no critério nem na spec.
    manual_settings: dict[str, str] = Field(default_factory=dict)
    # Origem dos dados do projeto (0.1.3). Ausente = "nao_declarada" no manifest; o SDQE
    # nunca presume "real" (decisão D-08 do M1).
    data_origin: Literal["real", "simulado"] | None = None
    # 0.2.0 (REQ-03): tipo do documento da spec declarado pela pessoa; ausente = sugestão.
    document_type: str | None = None
    # 0.2.0 (REQ-05): fontes complementares. A spec entra sempre como fonte "spec", com
    # autoridade define_comportamento; autoridade padrão das demais é "contexto".
    sources: list[SourceDecl] = Field(default_factory=list)
    # P2 (D-P2-06): risco declarado por pessoa; ausente = nada muda.
    risk: RiskConfig | None = None
    # M5 (D-DASH-06): ausente = os comandos não geram o dashboard.
    painel: PainelConfig | None = None

    @model_validator(mode="after")
    def _intake(self) -> ProjectConfig:
        if self.document_type is not None and self.document_type not in DOCUMENT_TYPES:
            raise ValueError(
                f"document_type inválido: {self.document_type!r}; use um de: "
                + ", ".join(DOCUMENT_TYPES)
            )
        for s in self.sources:
            if s.id == "spec":
                raise ValueError("o id de fonte 'spec' é reservado para a especificação")
            if s.authority == "define_comportamento":
                raise ValueError(
                    f"fonte {s.id}: só a especificação (campo 'spec') define o comportamento"
                )
        return self

    @model_validator(mode="after")
    def _command_block(self) -> ProjectConfig:
        if self.adapter == "comando" and self.command is None:
            raise ValueError("'adapter': 'comando' exige o bloco 'command'")
        return self


class Project:
    def __init__(self, root: Path, config: ProjectConfig) -> None:
        self.root = root.resolve()
        self.config = config
        for rel in [
            config.spec,
            *config.source_paths,
            config.generated_tests_dir,
            *(config.test_paths or []),
            config.app_context or ".",
            config.manual_tests_dir,
            *(
                [config.prd.path, config.prd.questions, config.prd.decisions or "."]
                if config.prd
                else []
            ),
            config.approval.file if config.approval else ".",
            config.test_spec.file,
            config.test_spec.approvals_file,
            config.test_spec.markdown,
        ]:
            self.inside(rel)
        try:
            register_sources(self.root, config.sources)
        except SourceError as exc:
            raise ConfigError(str(exc)) from exc

    @classmethod
    def load(cls, root: Path) -> Project:
        path = root / CONFIG_NAME
        if not path.is_file():
            raise ConfigError(f"{CONFIG_NAME} não encontrado em {root}")
        try:
            cfg = ProjectConfig.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ConfigError(f"{CONFIG_NAME} inválido: {exc}") from exc
        return cls(root, cfg)

    def inside(self, rel: str | Path) -> Path:
        """Resolve ``rel`` e garante que fique dentro da raiz do projeto (RNF02)."""
        p = (self.root / rel).resolve()
        if p != self.root and self.root not in p.parents:
            raise ConfigError(f"caminho fora do projeto: {rel}")
        return p

    @property
    def spec_path(self) -> Path:
        return self.inside(self.config.spec)

    @property
    def generated_dir(self) -> Path:
        return self.inside(self.config.generated_tests_dir)

    @property
    def test_paths(self) -> list[str]:
        return self.config.test_paths or [self.config.generated_tests_dir]

    @property
    def manual_dir(self) -> Path:
        return self.inside(self.config.manual_tests_dir)

    @property
    def state_dir(self) -> Path:
        return self.inside(".sdqe")


def git_commit(root: Path) -> str | None:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],  # noqa: S607
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if res.returncode != 0:
        return None
    dirty = subprocess.run(
        ["git", "status", "--porcelain"],  # noqa: S607
        cwd=root,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    return res.stdout.strip() + ("+alteracoes" if dirty.stdout.strip() else "")


def _file_sha(project: Project, rel: str) -> str | None:
    path = project.inside(rel)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def input_versions(project: Project, spec_sha256: str, label: str | None = None) -> InputVersions:
    tests_rel = sorted({project.config.generated_tests_dir, *(project.config.test_paths or [])})
    test_files = file_hashes(project.root, tests_rel)
    return InputVersions(
        spec_path=project.config.spec,
        spec_sha256=spec_sha256,
        app_sha256=tree_hash(project.root, project.config.source_paths),
        tests_sha256=tree_hash_pairs(test_files),
        test_files=[FileHash(path=p, sha256=h) for p, h in test_files],
        git_commit=git_commit(project.root),
        prd_sha256=_file_sha(project, project.config.prd.path) if project.config.prd else None,
        label=label,
        **record_hashes(project),
    )


def record_hashes(project: Project) -> dict[str, str | None]:
    """Hashes da configuração e dos registros humanos (0.1.3; ``None`` = arquivo ausente)."""
    cfg = project.config
    sm = cfg.spec_mutation
    manual = project.manual_dir
    decisions = cfg.prd.decisions if cfg.prd else None
    return {
        "config_sha256": _file_sha(project, CONFIG_NAME),
        "approvals_sha256": _file_sha(project, cfg.approval.file) if cfg.approval else None,
        "test_approvals_sha256": _file_sha(project, TEST_APPROVALS),
        "suite_approval_sha256": _file_sha(project, sm.suite_approval),
        "manual_results_sha256": (
            tree_hash(project.root, [cfg.manual_tests_dir]) if manual.is_dir() else None
        ),
        "failure_reviews_sha256": _file_sha(project, FAILURE_REVIEWS),
        "equivalences_sha256": _file_sha(project, cfg.mutation.equivalences),
        "spec_equivalences_sha256": _file_sha(project, sm.equivalences),
        "traceability_sha256": _file_sha(project, sm.traceability),
        "spec_mutants_sha256": _file_sha(project, sm.implementations),
        "prd_decisions_sha256": _file_sha(project, decisions) if decisions else None,
    }
