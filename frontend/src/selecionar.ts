// Seleção de campos do documento: só lê, nunca soma, divide ou reclassifica.
import type { Indicator1, Indicators, Reason } from "./gerado/contrato";
import { hrefRota, type NomeRota } from "./rotas";

export type NomeIndicador = keyof Indicators;
export type Indicador = Indicator1;

/** JSON Pointer (RFC 6901) a partir das partes. */
export function ponteiro(...partes: (string | number)[]): string {
  return partes.map((p) => "/" + String(p).replace(/~/g, "~0").replace(/\//g, "~1")).join("");
}

/** Valor no documento apontado pelo JSON Pointer (para os testes de conferência). */
export function valorEm(doc: unknown, ptr: string): unknown {
  if (ptr === "") return doc;
  let atual: unknown = doc;
  for (const bruto of ptr.slice(1).split("/")) {
    const parte = bruto.replace(/~1/g, "/").replace(/~0/g, "~");
    if (atual === null || typeof atual !== "object") return undefined;
    atual = (atual as Record<string, unknown>)[parte];
  }
  return atual;
}

/** Métrica sem medida: N/A com o motivo, nunca 0. */
export function semMedida(ind: Indicador): boolean {
  return ind.metric.value === null || ["ausente", "invalido", "nao_aplicavel"].includes(ind.availability);
}

/** Primeiro motivo cujo code está na lista de preferência; sem preferido, o primeiro motivo. */
export function motivoPreferido(ind: Indicador, preferidos: readonly string[]): { motivo: Reason; indice: number } | null {
  const reasons = ind.reasons ?? [];
  for (const code of preferidos) {
    const i = reasons.findIndex((r) => r.code === code);
    if (i >= 0) return { motivo: reasons[i] as Reason, indice: i };
  }
  return reasons.length ? { motivo: reasons[0] as Reason, indice: 0 } : null;
}

export interface Apoio {
  rotulo: string;
  chave: string;
  icone?: string;
}

export interface DefAtalho {
  indicador: NomeIndicador;
  titulo: string;
  chave: string;
  unidade: string;
  unidadeIcone?: string;
  iconeFundo: string;
  apoio: Apoio[];
  nota?: string;
  notaIcone?: string;
  preferidos: readonly string[];
  /** mostra o motivo e, se true, os itens dele */
  mostrarMotivo: boolean;
  mostrarItens: boolean;
  rodape: { texto: string; rota: NomeRota; filtros: Record<string, readonly string[]> };
}

export const LACUNA = "Possível lacuna nos testes — requer investigação";
export const FALHA_NAO_DEFEITO = "falha de teste ainda não é defeito confirmado";

export const ATALHOS: readonly DefAtalho[] = [
  {
    indicador: "specification_quality",
    titulo: "Problemas na especificação",
    chave: "alerts",
    unidade: "alertas",
    iconeFundo: "bi-file-earmark-text",
    apoio: [{ rotulo: "Critérios bloqueados", chave: "blocked" }],
    preferidos: [],
    mostrarMotivo: true,
    mostrarItens: false,
    rodape: { texto: "Investigar alertas da spec", rota: "qualidade", filtros: { indicador: ["specification_quality"], tipo: ["alerta"] } },
  },
  {
    indicador: "requirement_coverage",
    titulo: "Critérios sem cobertura",
    chave: "without_test",
    unidade: "sem teste",
    iconeFundo: "bi-diagram-3",
    apoio: [{ rotulo: "Cobertos em parte", chave: "partial" }],
    preferidos: ["criterio_sem_teste"],
    mostrarMotivo: true,
    mostrarItens: true,
    rodape: { texto: "Abrir a matriz filtrada", rota: "rastreabilidade", filtros: { estado: ["sem_teste"] } },
  },
  {
    indicador: "specification_compliance",
    titulo: "Problemas de conformidade",
    chave: "nao_conforme_confirmado",
    unidade: "confirmada por pessoa",
    unidadeIcone: "bi-x-octagon-fill",
    iconeFundo: "bi-patch-exclamation",
    apoio: [
      { rotulo: "Em investigação (não confirmada)", chave: "falha_em_investigacao", icone: "bi-search" },
      { rotulo: "Não verificado", chave: "nao_verificado" },
    ],
    preferidos: ["nao_conforme_confirmado", "falha_em_investigacao", "conformidade_nao_comprovada"],
    mostrarMotivo: true,
    mostrarItens: true,
    rodape: {
      texto: "Investigar conformidade",
      rota: "qualidade",
      filtros: { indicador: ["specification_compliance"], estado: ["nao_conforme_confirmado", "falha_em_investigacao", "nao_verificado"] },
    },
  },
  {
    indicador: "test_pass_rate",
    titulo: "Falhas na execução de testes",
    chave: "falhou",
    unidade: "falharam",
    iconeFundo: "bi-play-circle",
    apoio: [{ rotulo: "Não executaram", chave: "nao_executou" }],
    nota: FALHA_NAO_DEFEITO,
    preferidos: ["testes_falharam", "testes_nao_executaram"],
    mostrarMotivo: true,
    mostrarItens: false,
    rodape: { texto: "Ver testes que falharam", rota: "execucao", filtros: { estado: ["falhou"] } },
  },
  {
    indicador: "code_mutation_score",
    titulo: "Mutantes de código sobreviventes",
    chave: "survived",
    unidade: "sobreviveram",
    iconeFundo: "bi-bug",
    apoio: [],
    nota: LACUNA,
    notaIcone: "bi-bug",
    preferidos: [],
    mostrarMotivo: false,
    mostrarItens: false,
    rodape: { texto: "Ver sobreviventes", rota: "qualidade", filtros: { indicador: ["code_mutation_score"], estado: ["Survived"] } },
  },
  {
    indicador: "specification_mutation_score",
    titulo: "Mutantes de especificação sobreviventes",
    chave: "survived",
    unidade: "sobreviveram",
    iconeFundo: "bi-file-earmark-diff",
    apoio: [],
    nota: LACUNA,
    notaIcone: "bi-bug",
    preferidos: [],
    mostrarMotivo: false,
    mostrarItens: false,
    rodape: { texto: "Abrir a mutação da spec", rota: "mutacao-spec", filtros: { estado: ["Survived"] } },
  },
];

export function hrefAtalho(a: DefAtalho): string {
  return hrefRota(a.rodape.rota, a.rodape.filtros);
}

/** O número do atalho é uma contagem do documento, ou N/A quando não há medida. */
export function numeroAtalho(ind: Indicador, chave: string): number | null {
  if (semMedida(ind)) return null;
  const v = ind.counts?.[chave];
  return typeof v === "number" ? v : null;
}

export interface DefCard {
  indicador: NomeIndicador;
  subtitulo?: string;
  mostrarRotuloMetrica: boolean;
  /** "de" ou "mortos de" */
  meio: string;
  sufixo: string;
  relatorio: { texto: string; rota: NomeRota; filtros?: Record<string, readonly string[]> };
  grafico?: DefGrafico;
}

export interface ParteGrafico {
  chave: string;
  rotulo: string;
  cor: string;
}

export interface DefGrafico {
  id: string;
  tipo: "barra" | "rosca";
  eixo: string;
  descricao: string;
  partes: readonly ParteGrafico[];
}

const MUTACAO: readonly ParteGrafico[] = [
  { chave: "killed", rotulo: "Killed", cor: "--bs-success" },
  { chave: "survived", rotulo: "Survived", cor: "--bs-warning" },
  { chave: "equivalent", rotulo: "Equivalent", cor: "--bs-info" },
  { chave: "invalid", rotulo: "Invalid", cor: "--bs-secondary" },
  { chave: "indeterminate", rotulo: "Indeterminado", cor: "--bs-gray-500" },
  { chave: "not_measured", rotulo: "Não medido", cor: "--bs-gray-400" },
  { chave: "unclassified", rotulo: "Sem classificação", cor: "--bs-gray-300" },
];

export const CARDS: readonly DefCard[] = [
  {
    indicador: "specification_quality",
    mostrarRotuloMetrica: true,
    meio: "de",
    sufixo: "critérios",
    relatorio: { texto: "Abrir relatório", rota: "qualidade", filtros: { indicador: ["specification_quality"] } },
  },
  {
    indicador: "requirement_coverage",
    mostrarRotuloMetrica: false,
    meio: "de",
    sufixo: "critérios elegíveis",
    relatorio: { texto: "Abrir a matriz", rota: "rastreabilidade" },
    grafico: {
      id: "grafico-cobertura",
      tipo: "barra",
      eixo: "Critérios",
      descricao: "Situação dos critérios: cobertos, parciais, sem teste, bloqueados, manuais e não medidos (contagens do documento)",
      partes: [
        { chave: "covered", rotulo: "Cobertos", cor: "--bs-success" },
        { chave: "partial", rotulo: "Parciais", cor: "--bs-warning" },
        { chave: "without_test", rotulo: "Sem teste", cor: "--bs-danger" },
        { chave: "blocked", rotulo: "Bloqueados", cor: "--bs-secondary" },
        { chave: "manual", rotulo: "Manuais", cor: "--bs-info" },
        { chave: "not_measured", rotulo: "Não medidos", cor: "--bs-gray-400" },
      ],
    },
  },
  {
    indicador: "specification_compliance",
    mostrarRotuloMetrica: true,
    meio: "de",
    sufixo: "critérios",
    relatorio: { texto: "Abrir relatório", rota: "qualidade", filtros: { indicador: ["specification_compliance"] } },
    grafico: {
      id: "grafico-conformidade",
      tipo: "barra",
      eixo: "Critérios",
      descricao: "Situação de conformidade dos critérios (contagens do documento)",
      partes: [
        { chave: "conforme", rotulo: "Conforme", cor: "--bs-success" },
        { chave: "conforme_parcial", rotulo: "Conforme parcial", cor: "--bs-teal" },
        { chave: "indicio_conformidade", rotulo: "Indício de conformidade", cor: "--bs-info" },
        { chave: "falha_em_investigacao", rotulo: "Em investigação", cor: "--bs-warning" },
        { chave: "nao_conforme_confirmado", rotulo: "Não conforme confirmado", cor: "--bs-danger" },
        { chave: "nao_verificado", rotulo: "Não verificado", cor: "--bs-gray-400" },
      ],
    },
  },
  {
    indicador: "test_pass_rate",
    mostrarRotuloMetrica: false,
    meio: "de",
    sufixo: "testes passaram",
    relatorio: { texto: "Abrir relatório", rota: "execucao" },
    grafico: {
      id: "grafico-testes",
      tipo: "rosca",
      eixo: "Testes automáticos",
      descricao: "Resultado dos testes automáticos: passou, falhou, não executou (contagens do documento)",
      partes: [
        { chave: "passou", rotulo: "Passou", cor: "--bs-success" },
        { chave: "falhou", rotulo: "Falhou", cor: "--bs-danger" },
        { chave: "nao_executou", rotulo: "Não executou", cor: "--bs-gray-400" },
      ],
    },
  },
  {
    indicador: "code_mutation_score",
    subtitulo: "Código",
    mostrarRotuloMetrica: false,
    meio: "mortos de",
    sufixo: "pontuáveis",
    relatorio: { texto: "Abrir relatório", rota: "qualidade", filtros: { indicador: ["code_mutation_score"] } },
    grafico: { id: "grafico-code", tipo: "barra", eixo: "Mutantes", descricao: "Estados dos mutantes de código (contagens do documento)", partes: MUTACAO },
  },
  {
    indicador: "specification_mutation_score",
    subtitulo: "Especificação",
    mostrarRotuloMetrica: false,
    meio: "mortos de",
    sufixo: "pontuáveis",
    relatorio: { texto: "Abrir relatório", rota: "mutacao-spec" },
    grafico: { id: "grafico-spec", tipo: "barra", eixo: "Mutantes", descricao: "Estados dos mutantes de especificação (contagens do documento)", partes: MUTACAO },
  },
];

/** Partes do gráfico presentes em counts, com o valor como está no documento. */
export function partesPresentes(ind: Indicador, g: DefGrafico): (ParteGrafico & { valor: number })[] {
  const out: (ParteGrafico & { valor: number })[] = [];
  for (const p of g.partes) {
    const v = ind.counts?.[p.chave];
    if (typeof v === "number") out.push({ ...p, valor: v });
  }
  return out;
}
