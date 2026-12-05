// Rótulos, ícones e classes dos estados (adaptacao-sdqe.md, seção 4). Nenhum cálculo de
// indicador: só tradução de valores do contrato para texto e forma.
import type { Availability, Classification, DataOrigin2, Freshness } from "./gerado/contrato";

export interface Visual {
  texto: string;
  icone: string;
  /** classe de cor do texto do selo */
  enfase: string;
}

export const CLASSIFICACAO: Record<"adequado" | "atencao" | "critico" | "null", Visual & { fundo: string; card: string }> = {
  adequado: { texto: "Adequado", icone: "bi-check-circle-fill", enfase: "text-success-emphasis", fundo: "text-bg-success", card: "card-success" },
  atencao: { texto: "Atenção", icone: "bi-exclamation-triangle-fill", enfase: "text-warning-emphasis", fundo: "text-bg-warning", card: "card-warning" },
  critico: { texto: "Crítico", icone: "bi-x-octagon-fill", enfase: "text-danger-emphasis", fundo: "text-bg-danger", card: "card-danger" },
  null: { texto: "Sem classificação", icone: "bi-dash-circle", enfase: "text-body-secondary", fundo: "text-bg-secondary", card: "card-secondary" },
};

export function classificacao(c: Classification) {
  return CLASSIFICACAO[c ?? "null"];
}

export const DISPONIBILIDADE: Record<Availability, Visual & { classe: string }> = {
  disponivel: { texto: "Disponível", icone: "bi-check2-circle", enfase: "", classe: "" },
  incompleto: { texto: "Incompleto", icone: "bi-hourglass-split", enfase: "", classe: "sdqe-disp-incompleto" },
  invalido: { texto: "Inválido", icone: "bi-shield-x", enfase: "", classe: "sdqe-disp-invalido" },
  ausente: { texto: "Sem dados", icone: "bi-cloud-slash", enfase: "", classe: "sdqe-disp-ausente" },
  nao_aplicavel: { texto: "Não se aplica", icone: "bi-dash-circle", enfase: "", classe: "" },
};

export function atualidade(f: Freshness): Visual {
  if (f === "atual") return { texto: "Atual", icone: "bi-clock", enfase: "" };
  if (f === "desatualizado")
    return { texto: "Desatualizado", icone: "bi-clock-history", enfase: "border-info text-info-emphasis bg-info-subtle" };
  return { texto: "Atualidade não informada", icone: "bi-question-circle", enfase: "" };
}

export function origem(o: DataOrigin2): Visual {
  switch (o) {
    case "real":
      return { texto: "Real", icone: "bi-database-check", enfase: "" };
    case "simulado":
      return { texto: "Simulado", icone: "bi-cone-striped", enfase: "border-warning text-warning-emphasis bg-warning-subtle" };
    case "nao_declarada":
      return { texto: "Origem não declarada", icone: "bi-question-diamond", enfase: "" };
    default:
      return { texto: "Origem não informada", icone: "bi-question-diamond", enfase: "" };
  }
}

// Human Override (D-HO-07): "Aprovado com exceções" é estado próprio, com ícone e cor diferentes de
// "Aprovado" (aprovação integral); nunca é mostrado como aprovação integral.
export const GATE: Record<"aprovado" | "aprovado_com_excecoes" | "reprovado" | "incompleto", Visual & { callout: string; botao: string }> = {
  aprovado: { texto: "Aprovado", icone: "bi-shield-check", enfase: "text-success-emphasis", callout: "callout-success", botao: "btn-outline-success" },
  aprovado_com_excecoes: { texto: "Aprovado com exceções", icone: "bi-shield-fill-exclamation", enfase: "text-info-emphasis", callout: "callout-info", botao: "btn-outline-info" },
  reprovado: { texto: "Reprovado", icone: "bi-shield-x", enfase: "text-danger-emphasis", callout: "callout-danger", botao: "btn-outline-danger" },
  incompleto: { texto: "Incompleto", icone: "bi-shield-exclamation", enfase: "text-warning-emphasis", callout: "callout-warning", botao: "btn-outline-warning" },
};

/** Formata um número já presente no documento (bounds) como percentual pt-BR com 1 casa. */
export function percentual(n: number): string {
  return `${n.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;
}

export const SEM_MOTIVO = "motivo não disponibilizado no documento";
