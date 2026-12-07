// M4.6: variantes da demo Python (contrato 1.1) para o Quality Gate Report. Cada uma muda só os
// campos que o critério cita, segue as regras do núcleo (evaluate_gate e risco.reasons) e continua
// válida no schema. O motivo do gate e o motivo do indicador mudam juntos, no mesmo índice.
import { demoPythonV11, type Doc } from "./variantes";

export const XSS = "<img src=x onerror=alert(1)>";
const qg = (d: Doc) => d.indicators.quality_gate;

/** Acrescenta um motivo ao gate e ao indicador, com uma evidência que existe no documento. */
function motivo(d: Doc, code: string, artifact: string, items: string[]): void {
  const q = qg(d);
  q.gate.reasons.push({ artifact, code, items });
  q.reasons.push({ code, evidence: [...q.metric.evidence], items, message: `motivo do gate (${artifact})` });
}

function risco(d: Doc): void {
  qg(d).gate_context.risk_gate = {
    levels: ["alto", "baixo"],
    note: "níveis e políticas declarados por pessoa no sdqe.json; o risco nunca remove motivo do Quality Gate; mutation_score_min usa o score da execução inteira",
    requirements: [
      { requirement_id: "RF-001", level: "alto", required: ["mutation_score_min", "test_pass"], met: ["test_pass"], missing: ["mutation_score_min"], manual_validation: "necessaria" },
      { requirement_id: "RF-002", level: null, required: [], met: [], missing: [], manual_validation: "necessaria" },
    ],
  };
  motivo(d, "evidencia_risco_insuficiente", "manifest.json", ["RF-001"]);
  motivo(d, "risco_nao_classificado", "manifest.json", ["RF-002"]);
}

export const VARIANTES_GATE: Record<string, () => Doc> = {
  /** CA-007, CA-020: aprovado com exceção humana no perfil padrão (código 0). */
  excecoes: () => {
    const d = demoPythonV11();
    const q = qg(d);
    q.gate = { code: 0, profile: "padrao", reasons: [], status: "aprovado_com_excecoes" };
    q.reasons = [];
    motivo(d, "excecao_humana", "analysis.json", ["CA-001"]);
    q.classification = "atencao";
    q.metric.display = "aprovado_com_excecoes";
    q.gate_context.exceptions = ["CA-001"];
    return d;
  },
  /** CA-008: execução incompleta (código 2) com a etapa que não terminou. */
  incompleto: () => {
    const d = demoPythonV11();
    const q = qg(d);
    q.gate.code = 2;
    q.gate.status = "incompleto";
    q.metric.display = "incompleto";
    motivo(d, "etapa_incompleta", "manifest.json", ["executar"]);
    q.availability = "incompleto";
    q.availability_reason = { code: "execucao_incompleta", evidence: [], items: [], message: "gate de execução incompleta" };
    return d;
  },
  /** CA-009: evidência da métrica do gate trocada por um id inexistente. */
  "evidencia-quebrada-gate": () => {
    const d = demoPythonV11();
    qg(d).metric.evidence = ["ev-inexistente"];
    return d;
  },
  /** CA-016: aprovado sem motivos. */
  "sem-motivos": () => {
    const d = demoPythonV11();
    const q = qg(d);
    q.gate = { code: 0, profile: "padrao", reasons: [], status: "aprovado" };
    q.reasons = [];
    q.classification = "adequado";
    q.metric.display = "aprovado";
    return d;
  },
  /** CA-022: exceções indisponíveis na fonte. */
  "contexto-indisponivel": () => {
    const d = demoPythonV11();
    const gc = qg(d).gate_context;
    gc.exceptions = null;
    gc.unavailable_fields = ["exceptions"];
    return d;
  },
  /** CA-024: gate por risco avaliado, com os motivos que o núcleo acrescenta. */
  risco: () => {
    const d = demoPythonV11();
    risco(d);
    return d;
  },
  /** CA-027: tentativa mais nova do gate que falhou. */
  "tentativa-falhou": () => {
    const d = demoPythonV11();
    d.snapshot.newer_failed_attempts = [{ indicator: "quality_gate", run_id: "20261206T205000Z-c0ffee" }];
    return d;
  },
  /** CA-035: marcação num item do primeiro motivo e na nota do risco. */
  xss: () => {
    const d = demoPythonV11();
    risco(d);
    qg(d).gate.reasons[0].items[0] = XSS;
    qg(d).reasons[0].items[0] = XSS;
    qg(d).gate_context.risk_gate.note = XSS;
    return d;
  },
  /** CA-036: item de 2.000 caracteres sem espaços. */
  "texto-longo": () => {
    const d = demoPythonV11();
    const x = "x".repeat(2000);
    qg(d).gate.reasons[0].items[0] = x;
    qg(d).reasons[0].items[0] = x;
    return d;
  },
};
