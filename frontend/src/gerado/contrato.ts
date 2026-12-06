// GERADO por frontend/scripts/gerar-contrato.mjs a partir de docs/schemas/indicators.v1.schema.json
// schema $id sdqe/indicators/1.0 · sha256 02cbc56bd6c497fabd82d65638321788df3d8ba44ee7fca60081bb1f78cbdafa
// Não edite à mão: rode `npm run gerar`.
/* eslint-disable */
export type SchemaVersion = "1.0" | "1.1";
export type Kind = "indicators";
export type IndicatorsVersion = "indicators.v1";
export type Name = "sdqe";
export type Version = string;
export type DataOrigin = "real" | "simulado" | "nao_declarada";
/**
 * maior finished_at das execuções usadas
 */
export type AsOf = string | null;
export type Source = "projeto" | "execucao_base";
export type RunId = string | null;
export type RunId1 = string;
export type Command = string;
export type FinishedAt = string | null;
export type Status = "completa" | "incompleta";
/**
 * sdqe_version do manifest: define o formato dos artefatos
 */
export type Format = string;
export type DataOrigin1 = "real" | "simulado" | "nao_declarada";
/**
 * 1.1: status do quality_gate gravado no manifest; null sem gate
 */
export type QualityGateStatus = string | null;
export type Runs = RunRef[];
/**
 * <run_id>/<kind>
 */
export type Id = string;
export type RunId2 = string;
export type Kind1 = string;
export type Path = string;
export type Sha256 = string;
export type Artifacts = ArtifactRef[];
export type Id1 = string;
export type Artifact = string;
export type Pointer = string;
export type Line = number | null;
export type Excerpt = string | null;
export type Evidence = Evidence1[];
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Indicator".
 */
export type Indicator = Indicator1;
export type Id2 = string;
export type Label = string;
export type Classification = ("adequado" | "atencao" | "critico") | null;
export type Availability = "disponivel" | "ausente" | "incompleto" | "invalido" | "nao_aplicavel";
export type Code = string;
export type Message = string;
export type Items = string[];
export type Evidence2 = string[];
export type Freshness = ("atual" | "desatualizado") | null;
export type RequiredInputs = string[];
export type MismatchedInputs = string[];
export type DataOrigin2 = ("real" | "simulado" | "nao_declarada") | null;
export type RunId3 = string;
export type Command1 = string;
export type Artifacts1 = string[];
export type RunId4 = string;
export type Artifact1 = string;
export type Purpose = string;
export type HashesChecked = string[];
export type Evidence3 = string[];
export type Complementary = Complementary1[];
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Metric".
 */
export type Metric = Metric1;
export type Name1 = string;
export type Label1 = string;
export type Value = number | null;
export type Numerator = number | null;
export type Denominator = number | null;
export type Unit = "percent";
export type Display = string;
export type Inferred = boolean;
export type Low = number;
export type High = number;
export type Evidence4 = string[];
export type SecondaryMetrics = Metric[];
export type Id3 = string;
export type Kind2 = "criterio" | "requisito" | "teste" | "mutante" | "alerta";
export type State = string;
export type Origin = string | null;
export type EvidenceLevel = ("experimental" | "revisada") | null;
export type ProbableOrigin = string | null;
export type ConfirmedOrigin = string | null;
export type InferredFields = string[];
export type EquivalenceClaimPending = boolean | null;
export type Reasons = string[];
export type Limitations = string[];
export type Evidence5 = string[];
export type Type = string;
export type Role = string;
/**
 * @minItems 1
 * @maxItems 1
 */
export type Evidence6 = [string];
export type Fields = string[];
export type Sources = DetailSource[];
export type UnavailableFields = string[];
export type Items1 = Item[];
export type Reasons1 = Reason[];
export type Limitations1 = string[];
export type RunId5 = string;
export type FinishedAt1 = string | null;
export type RunStatus = "completa" | "incompleta";
export type ArtifactAvailability = "disponivel" | "ausente" | "incompleto" | "invalido";
export type MismatchedInputs1 = string[];
export type RunId6 = string;
export type FinishedAt2 = string | null;
export type Items2 = string[];
export type Resolved = boolean;
export type Kind3 = "revalidado" | "especificacao_alterada" | "misto";
export type RunId7 = string;
export type Items3 = string[];
export type Evidence7 = string[];
export type CriticalHistory = CriticalRecord[];
export type Code1 = 0 | 1 | 2;
export type Status1 = "aprovado" | "aprovado_com_excecoes" | "reprovado" | "incompleto";
export type Profile = "padrao" | "oficial";
export type Code2 = string;
/**
 * artefato da execução de onde vem o motivo
 */
export type Artifact2 = string | null;
/**
 * critérios, requisitos, regras, testes ou etapas
 */
export type Items4 = string[];
export type Reasons2 = GateReason[];
export type Consistent = boolean;
export type Stale = string[];
export type Complete = boolean;
export type Missing = string[];
export type Incomplete = string[];
export type Invalid = string[];
export type Indicator2 = string;
export type RunId8 = string;
export type Items5 = string[];
export type UnresolvedCritical = UnresolvedCritical1[];
export type Indicator3 = string;
export type RunId9 = string;
export type NewerFailedAttempts = Attempt[];
export type Undefined = string[];
export type Availability1 = "disponivel" | "ausente" | "invalido";
export type Freshness1 = ("atual" | "desatualizado") | null;
export type RunId10 = string | null;
export type MismatchedInputs2 = string[];

export interface IndicatorsDocument {
  schema_version?: SchemaVersion;
  kind?: Kind;
  indicators_version?: IndicatorsVersion;
  generator: Generator;
  project: ProjectInfo;
  as_of: AsOf;
  reference: Reference;
  runs: Runs;
  artifacts: Artifacts;
  evidence: Evidence;
  indicators: Indicators;
  snapshot: Snapshot;
  /**
   * 1.1
   */
  glossary?: Glossary | null;
  /**
   * 1.1
   */
  change_impact?: ChangeImpact | null;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Generator".
 */
export interface Generator {
  name?: Name;
  version: Version;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "ProjectInfo".
 */
export interface ProjectInfo {
  data_origin: DataOrigin;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Reference".
 */
export interface Reference {
  source: Source;
  run_id?: RunId;
  inputs: Inputs;
}
export interface Inputs {
  [k: string]: string | null;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "RunRef".
 */
export interface RunRef {
  run_id: RunId1;
  command: Command;
  finished_at: FinishedAt;
  status: Status;
  format: Format;
  data_origin: DataOrigin1;
  inputs: Inputs1;
  quality_gate_status?: QualityGateStatus;
}
export interface Inputs1 {
  [k: string]: string | null;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "ArtifactRef".
 */
export interface ArtifactRef {
  id: Id;
  run_id: RunId2;
  kind: Kind1;
  path: Path;
  sha256: Sha256;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Evidence".
 */
export interface Evidence1 {
  id: Id1;
  artifact: Artifact;
  pointer: Pointer;
  line?: Line;
  excerpt?: Excerpt;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Indicators".
 */
export interface Indicators {
  specification_quality: Indicator;
  requirement_coverage: Indicator;
  specification_compliance: Indicator;
  test_pass_rate: Indicator;
  code_mutation_score: Indicator;
  specification_mutation_score: Indicator;
  quality_gate: Indicator;
}
export interface Indicator1 {
  id: Id2;
  label: Label;
  classification: Classification;
  availability: Availability;
  availability_reason?: Reason | null;
  freshness: Freshness;
  required_inputs: RequiredInputs;
  mismatched_inputs?: MismatchedInputs;
  data_origin?: DataOrigin2;
  source?: Source1 | null;
  metric: Metric;
  secondary_metrics?: SecondaryMetrics;
  counts?: Counts;
  items?: Items1;
  reasons?: Reasons1;
  limitations?: Limitations1;
  latest_attempt?: LatestAttempt | null;
  critical_history?: CriticalHistory;
  /**
   * só no indicador quality_gate
   */
  gate?: QualityGate | null;
  /**
   * 1.1: mutação por operador
   */
  breakdown?: Breakdown | null;
  /**
   * 1.1: só no quality_gate
   */
  gate_context?: Detail | null;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Reason".
 */
export interface Reason {
  code: Code;
  message: Message;
  items?: Items;
  evidence?: Evidence2;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Source".
 */
export interface Source1 {
  run_id: RunId3;
  command: Command1;
  artifacts: Artifacts1;
  complementary?: Complementary;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Complementary".
 */
export interface Complementary1 {
  run_id: RunId4;
  artifact: Artifact1;
  purpose: Purpose;
  hashes_checked: HashesChecked;
  evidence?: Evidence3;
}
export interface Metric1 {
  name: Name1;
  label: Label1;
  value: Value;
  numerator: Numerator;
  denominator: Denominator;
  unit?: Unit;
  display: Display;
  inferred?: Inferred;
  bounds?: Bounds | null;
  evidence?: Evidence4;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Bounds".
 */
export interface Bounds {
  low: Low;
  high: High;
}
export interface Counts {
  [k: string]: number;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Item".
 */
export interface Item {
  id: Id3;
  kind: Kind2;
  state: State;
  origin?: Origin;
  evidence_level?: EvidenceLevel;
  probable_origin?: ProbableOrigin;
  confirmed_origin?: ConfirmedOrigin;
  inferred_fields?: InferredFields;
  equivalence_claim_pending?: EquivalenceClaimPending;
  reasons?: Reasons;
  limitations?: Limitations;
  evidence?: Evidence5;
  /**
   * 1.1
   */
  detail?: Detail | null;
}
/**
 * 1.1: detalhe copiado dos artefatos, com a fonte de cada campo (RF-011 do M4.0).
 *
 * Os campos copiados dependem de ``type`` (tabela em ``sdqe.indicadores.detalhe``).
 *
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Detail".
 */
export interface Detail {
  type: Type;
  sources: Sources;
  unavailable_fields?: UnavailableFields;
  [k: string]: unknown;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "DetailSource".
 */
export interface DetailSource {
  role: Role;
  evidence: Evidence6;
  fields: Fields;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "LatestAttempt".
 */
export interface LatestAttempt {
  run_id: RunId5;
  finished_at: FinishedAt1;
  run_status: RunStatus;
  artifact_availability: ArtifactAvailability;
  mismatched_inputs?: MismatchedInputs1;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "CriticalRecord".
 */
export interface CriticalRecord {
  run_id: RunId6;
  finished_at: FinishedAt2;
  items: Items2;
  resolved: Resolved;
  resolution?: Resolution | null;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Resolution".
 */
export interface Resolution {
  kind: Kind3;
  run_id: RunId7;
  items: Items3;
  evidence?: Evidence7;
}
/**
 * Gate calculado pelo núcleo, pela mesma função que define o código de saída (N-01).
 *
 * ``aprovado`` é aprovação integral. ``aprovado_com_excecoes`` (código 0, só no perfil padrão)
 * é aprovação com exceções humanas autorizadas: nunca equivale a ``aprovado`` (D-HO-07).
 *
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "QualityGate".
 */
export interface QualityGate {
  code: Code1;
  status: Status1;
  profile: Profile;
  reasons: Reasons2;
}
/**
 * Um motivo do Quality Gate: o que fez a execução não ser aprovada.
 *
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "GateReason".
 */
export interface GateReason {
  code: Code2;
  artifact: Artifact2;
  items: Items4;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Breakdown".
 */
export interface Breakdown {
  by_operator: ByOperator;
}
export interface ByOperator {
  [k: string]: {
    [k: string]: number;
  };
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Snapshot".
 */
export interface Snapshot {
  temporal: Temporal;
  completeness: Completeness;
  quality: QualitySummary;
  newer_failed_attempts: NewerFailedAttempts;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Temporal".
 */
export interface Temporal {
  consistent: Consistent;
  stale: Stale;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Completeness".
 */
export interface Completeness {
  complete: Complete;
  missing: Missing;
  incomplete: Incomplete;
  invalid: Invalid;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "QualitySummary".
 */
export interface QualitySummary {
  counts: Counts1;
  unresolved_critical: UnresolvedCritical;
}
export interface Counts1 {
  [k: string]: number;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "UnresolvedCritical".
 */
export interface UnresolvedCritical1 {
  indicator: Indicator2;
  run_id: RunId8;
  items: Items5;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Attempt".
 */
export interface Attempt {
  indicator: Indicator3;
  run_id: RunId9;
}
/**
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "Glossary".
 */
export interface Glossary {
  reasons: Reasons3;
  undefined: Undefined;
}
export interface Reasons3 {
  [k: string]: string;
}
/**
 * 1.1: impacto de mudança, selecionado pelas regras do RF-007 (RF-016 do M4.0).
 *
 * This interface was referenced by `IndicatorsDocument`'s JSON-Schema
 * via the `definition` "ChangeImpact".
 */
export interface ChangeImpact {
  availability: Availability1;
  availability_reason?: Reason | null;
  freshness: Freshness1;
  run_id: RunId10;
  mismatched_inputs?: MismatchedInputs2;
  detail?: Detail | null;
}
