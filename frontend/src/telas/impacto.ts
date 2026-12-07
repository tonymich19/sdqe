// Change Impact Report (M4.5, #/impacto): o bloco change_impact do contrato 1.1 (impacto entre duas
// versões das entradas, gravado por `sdqe impacto`). Não é indicador: o relatório não conta nem
// compara nada, só copia campos. Testes a revisar são associação inferida (id do critério citado no
// arquivo de teste), nunca dependência comprovada. Blocos visuais comuns em ./relatorio.
import { h, icone, type Filho } from "../dom";
import { quebrasPorIndicador, type Quebra } from "../evidencias";
import { atualidade, DISPONIBILIDADE } from "../formatar";
import type { IndicatorsDocument } from "../gerado/contrato";
import { hrefRota, type Par } from "../rotas";
import { campo, marcador } from "./comum";
import { cabecalho, faixaOrigem } from "./overview";
import {
  barraFiltros,
  botaoEvidencia,
  card,
  compararIds,
  fixo,
  lerFiltros,
  lista,
  selectFiltro,
  seloConformidade,
  semLinhas,
  T,
  tabela,
  valor,
  type Contexto,
} from "./relatorio";

export const TI = {
  semImpacto10: "O documento não traz impacto de mudança (contrato 1.0).",
  inferida: "Associação inferida pelo SDQE: o arquivo de teste cita o id do critério. Não é dependência comprovada.",
  inalterado: "Nenhuma mudança entre as versões comparadas.",
  alterado: "Há mudanças entre as versões comparadas.",
  lacuna: "Critério sem teste associado: lacuna de cobertura",
  revalidar: "Revalidar",
} as const;

export const MUDANCA: Record<string, { texto: string; icone: string; enfase: string }> = {
  adicionado: { texto: "Adicionado", icone: "bi-plus-circle", enfase: "text-success-emphasis" },
  alterado: { texto: "Alterado", icone: "bi-pencil-square", enfase: "text-warning-emphasis" },
  removido: { texto: "Removido", icone: "bi-dash-circle", enfase: "text-danger-emphasis" },
};

type Reg = Record<string, unknown>;
const D = "/change_impact/detail";

const strs = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);

function listaMono(ptr: string, v: unknown): Filho {
  const xs = strs(v);
  if (!Array.isArray(v)) return valor(ptr, null);
  if (!xs.length) return fixo(T.vazia);
  return xs.map((x, j) => h("div", { class: "sdqe-mono text-break" }, campo("span", `${ptr}/${j}`, x)));
}

function seloMudanca(ptr: string, c: unknown): HTMLElement {
  const v = MUDANCA[String(c)] ?? { texto: String(c), icone: "bi-question-circle", enfase: "" };
  return h("span", { class: `sdqe-selo text-nowrap ${v.enfase}`, "data-estado-de": ptr, "data-estado": String(c) }, icone(v.icone), v.texto);
}

const ORDEM_MUDANCA = ["adicionado", "alterado", "removido"];

/** Ordem pedida no hash (id ou mudança); sem ordem, a do documento. */
function ordenarMudancas<T extends { x: Reg; i: number }>(ctx: Contexto, linhas: T[], chave: string): T[] {
  const o = ctx.f.ordem;
  if (!o) return linhas;
  const sinal = o.startsWith("-") ? -1 : 1;
  const pos = (c: unknown) => {
    const p = ORDEM_MUDANCA.indexOf(String(c));
    return p < 0 ? ORDEM_MUDANCA.length : p;
  };
  const cmp = o.endsWith("estado") ? (a: T, b: T) => pos(a.x.change) - pos(b.x.change) : (a: T, b: T) => compararIds(String(a.x[chave]), String(b.x[chave]));
  return [...linhas].sort((a, b) => sinal * cmp(a, b) || a.i - b.i);
}

function passa(ctx: Contexto, x: Reg, id: string, textos: string[]): boolean {
  const muda = lista(ctx.f, "mudanca");
  const req = lista(ctx.f, "requisito");
  const b = ctx.f.busca?.toLowerCase();
  return (
    (!muda.length || muda.includes(String(x.change))) &&
    (!req.length || req.includes(String(x.requirement_id))) &&
    (!b || [id, ...textos].join("\n").toLowerCase().includes(b))
  );
}

function resumoImpacto(ctx: Contexto, qs: readonly Quebra[]): HTMLElement {
  const ci = ctx.doc.change_impact!;
  const disp = DISPONIBILIDADE[ci.availability];
  const at = atualidade(ci.freshness);
  const d = ci.detail as Reg | null | undefined;
  const ids = (d?.sources as { evidence: string[] }[] | undefined)?.flatMap((s) => s.evidence) ?? [];
  return card(
    "Resumo do impacto",
    [
      qs.length
        ? h(
            "div",
            { class: "alert alert-warning small py-2 px-2 mb-2", role: "note", "data-integridade": "nao-confirmada" },
            h("strong", {}, icone("bi-exclamation-triangle-fill"), ` ${T.integridade}`),
            " Há referência de evidência do impacto que não existe no documento.",
          )
        : null,
      h(
        "div",
        { class: "d-flex flex-wrap gap-2 align-items-center mb-2" },
        marcador(disp.texto, disp.icone, disp.classe, "/change_impact/availability", ci.availability),
        ci.freshness ? marcador(at.texto, at.icone, at.enfase, "/change_impact/freshness", ci.freshness) : null,
        botaoEvidencia(ctx, "impacto de mudança", "/change_impact/detail/sources", ids),
      ),
      ci.mismatched_inputs?.length
        ? h("p", { class: "small mb-2" }, "Entradas divergentes: ", ci.mismatched_inputs.map((m, i) => [i ? " " : "", campo("span", `/change_impact/mismatched_inputs/${i}`, m, "badge bg-body-tertiary text-body border sdqe-mono")]))
        : null,
      ci.availability_reason
        ? h("p", { class: "small mb-2" }, "Motivo: ", campo("span", "/change_impact/availability_reason/message", ci.availability_reason.message), " (", campo("span", "/change_impact/availability_reason/code", ci.availability_reason.code, "sdqe-mono"), ")")
        : null,
      ci.run_id ? h("p", { class: "small mb-2" }, "execução ", campo("span", "/change_impact/run_id", ci.run_id, "sdqe-mono")) : null,
      d && typeof d.unchanged === "boolean"
        ? h("p", { class: "mb-0 fw-semibold", "data-estado-de": `${D}/unchanged`, "data-estado": String(d.unchanged) }, d.unchanged ? TI.inalterado : TI.alterado)
        : null,
    ],
    { "data-bloco": "resumo-impacto" },
  );
}

function versoes(d: Reg): HTMLElement {
  const ant = (d.previous ?? {}) as Reg;
  const atu = (d.current ?? {}) as Reg;
  const chaves = [...Object.keys(ant), ...Object.keys(atu).filter((k) => !(k in ant))].filter((k) => (ant[k] ?? null) !== null || (atu[k] ?? null) !== null);
  const corpo = chaves.length
    ? tabela(
        "tabela-versoes",
        "Versões comparadas",
        ["Entrada", "Anterior", "Atual"],
        null,
        chaves.map((k) =>
          h(
            "tr",
            { "data-entrada": k },
            h("th", { scope: "row", class: "sdqe-mono fw-normal small", "data-fixo": "" }, k),
            h("td", { class: "sdqe-mono small text-break" }, k in ant ? valor(`${D}/previous/${k}`, ant[k]) : fixo(T.indisponivel)),
            h("td", { class: "sdqe-mono small text-break" }, k in atu ? valor(`${D}/current/${k}`, atu[k]) : fixo(T.indisponivel)),
          ),
        ),
      )
    : h("p", { class: "small text-body-secondary mb-0" }, fixo(T.vazia));
  return card("Versões comparadas", corpo, { "data-bloco": "versoes" });
}

function requisitos(ctx: Contexto, d: Reg): HTMLElement {
  const xs = Array.isArray(d.requirements) ? (d.requirements as Reg[]) : null;
  let corpo: Filho;
  if (!xs) corpo = valor(`${D}/requirements`, null);
  else if (!xs.length) corpo = h("p", { class: "small mb-0" }, fixo(T.vazia));
  else {
    const filtradas = xs
      .map((x, i) => ({ x, i }))
      .filter(({ x }) => passa(ctx, x, String(x.requirement_id), strs(x.tests_to_review)));
    const linhas = ordenarMudancas(ctx, filtradas, "requirement_id").map(({ x, i }) => {
        const b = `${D}/requirements/${i}`;
        return h(
          "tr",
          { "data-item": String(x.requirement_id) },
          h("td", { class: "sdqe-mono" }, campo("span", `${b}/requirement_id`, String(x.requirement_id))),
          h("td", { "data-coluna": "mudanca" }, seloMudanca(`${b}/change`, x.change)),
          h("td", { "data-coluna": "campos", class: "small" }, listaMono(`${b}/fields_changed`, x.fields_changed)),
          h("td", { "data-coluna": "testes", class: "small" }, listaMono(`${b}/tests_to_review`, x.tests_to_review)),
        );
      });
    corpo = linhas.length ? tabela("tabela-requisitos-impacto", "Requisitos afetados", ["Requisito", "Mudança", "Campos alterados", "Testes potencialmente impactados"], null, linhas) : semLinhas(T.nenhumFiltro, "#/impacto");
  }
  return card("Requisitos afetados", corpo, { "data-bloco": "requisitos-impacto" });
}

function criterios(ctx: Contexto, d: Reg): HTMLElement {
  const xs = Array.isArray(d.criteria) ? (d.criteria as Reg[]) : null;
  const revalidar = strs(d.criteria_to_revalidate);
  const naMatriz = new Set((ctx.doc.indicators.requirement_coverage.items ?? []).map((x) => x.id));
  let corpo: Filho;
  if (!xs) corpo = valor(`${D}/criteria`, null);
  else if (!xs.length) corpo = h("p", { class: "small mb-0" }, fixo(T.vazia));
  else {
    const filtradas = xs
      .map((x, i) => ({ x, i }))
      .filter(({ x }) => passa(ctx, x, String(x.criterion_id), [String(x.before ?? ""), String(x.after ?? ""), ...strs(x.tests_to_review)]));
    const linhas = ordenarMudancas(ctx, filtradas, "criterion_id").map(({ x, i }) => {
        const b = `${D}/criteria/${i}`;
        const id = String(x.criterion_id);
        const idEl = campo("span", `${b}/criterion_id`, id);
        const r = revalidar.indexOf(id);
        return h(
          "tr",
          { "data-item": id },
          h("td", { "data-coluna": "criterio", class: "sdqe-mono text-nowrap" }, x.change !== "removido" && naMatriz.has(id) ? h("a", { href: hrefRota("rastreabilidade", { item: [id] }) }, idEl) : idEl),
          h("td", { "data-coluna": "requisito", class: "sdqe-mono small" }, campo("span", `${b}/requirement_id`, String(x.requirement_id))),
          h("td", { "data-coluna": "mudanca" }, seloMudanca(`${b}/change`, x.change)),
          h("td", { "data-coluna": "antes", class: "small text-break" }, valor(`${b}/before`, x.before ?? null)),
          h("td", { "data-coluna": "depois", class: "small text-break" }, valor(`${b}/after`, x.after ?? null)),
          h("td", { "data-coluna": "testes", class: "small" }, listaMono(`${b}/tests_to_review`, x.tests_to_review)),
          h(
            "td",
            { "data-coluna": "lacuna", class: "small" },
            x.coverage_gap === true
              ? h("span", { class: "text-warning-emphasis", "data-estado-de": `${b}/coverage_gap`, "data-estado": "true" }, icone("bi-exclamation-triangle"), ` ${TI.lacuna}`)
              : h("span", { class: "text-body-secondary" }, T.naoAplica),
          ),
          h(
            "td",
            { "data-coluna": "revalidar", class: "small" },
            r >= 0
              ? [h("div", { class: "fw-semibold", "data-estado-de": `${D}/criteria_to_revalidate/${r}`, "data-revalidar": "" }, icone("bi-arrow-repeat"), ` ${TI.revalidar}`), h("div", {}, seloConformidade(ctx.doc, id))]
              : h("span", { class: "text-body-secondary" }, T.naoAplica),
          ),
        );
      });
    corpo = linhas.length
      ? tabela("tabela-criterios-impacto", "Critérios afetados", ["Critério", "Requisito", "Mudança", "Texto anterior", "Texto atual", "Testes potencialmente impactados", "Lacuna", "Revalidação"], null, linhas)
      : semLinhas(T.nenhumFiltro, "#/impacto");
  }
  return card("Critérios afetados", [aviso(), corpo], { "data-bloco": "criterios-impacto" });
}

const aviso = () => h("div", { class: "alert alert-info small py-2", role: "note", "data-aviso": "inferida" }, icone("bi-lightbulb"), " ", TI.inferida);

function listas(ctx: Contexto, d: Reg): HTMLElement {
  const rev = strs(d.criteria_to_revalidate);
  return h(
    "div",
    { class: "row g-3" },
    h("div", { class: "col-lg-5" }, card("Testes potencialmente impactados", [aviso(), listaMono(`${D}/tests_to_review`, d.tests_to_review)], { "data-bloco": "testes-impactados" })),
    h(
      "div",
      { class: "col-lg-4" },
      card(
        "Critérios a revalidar",
        !Array.isArray(d.criteria_to_revalidate)
          ? valor(`${D}/criteria_to_revalidate`, null)
          : rev.length
            ? h(
                "ul",
                { class: "list-unstyled mb-0" },
                rev.map((id, j) => h("li", { class: "mb-1 d-flex flex-wrap gap-2 align-items-center" }, h("a", { href: hrefRota("rastreabilidade", { item: [id] }), class: "sdqe-mono" }, campo("span", `${D}/criteria_to_revalidate/${j}`, id)), seloConformidade(ctx.doc, id))),
              )
            : fixo(T.vazia),
        { "data-bloco": "revalidar" },
      ),
    ),
    h("div", { class: "col-lg-3" }, card("Regras do PRD alteradas", listaMono(`${D}/prd_rules_changed`, d.prd_rules_changed), { "data-bloco": "prd" })),
  );
}

export function impacto(doc: IndicatorsDocument, quebras: readonly Quebra[], reconhecidos: readonly Par[], ignoradosRota: readonly Par[]): HTMLElement[] {
  const ci = doc.change_impact ?? null;
  const d = (ci?.detail ?? null) as Reg | null;
  const lidos = d ? lerFiltros(doc, reconhecidos) : { f: { listas: {}, busca: null, ordem: null, item: null }, ignorados: [...reconhecidos] };
  const todosIgnorados = [...ignoradosRota, ...lidos.ignorados];
  const ctx: Contexto = { rota: "impacto", doc, f: lidos.f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
  const qs = quebras.filter((q) => q.caminho.startsWith("/change_impact/"));
  const reqIds: [string, string][] = [];
  for (const x of [...((d?.requirements as Reg[]) ?? []), ...((d?.criteria as Reg[]) ?? [])]) {
    const r = String(x.requirement_id);
    if (!reqIds.some(([v]) => v === r)) reqIds.push([r, r]);
  }
  const corpo: Filho = !ci
    ? card("Impacto de mudança", h("p", { class: "mb-0", "data-fixo": "" }, TI.semImpacto10), { "data-bloco": "sem-impacto" })
    : [
        h("div", { class: "row g-3" }, h("div", { class: "col-lg-5" }, resumoImpacto(ctx, qs)), d ? h("div", { class: "col-lg-7" }, versoes(d)) : null),
        d
          ? [
              card(
                "Filtros das mudanças",
                barraFiltros(ctx, "ci", [
                  selectFiltro(ctx, "ci", "mudanca", "Mudança", Object.entries(MUDANCA).map(([k, v]) => [k, v.texto] as const)),
                  selectFiltro(ctx, "ci", "requisito", "Requisito", reqIds),
                ]),
                { "data-bloco": "filtros-impacto" },
              ),
              requisitos(ctx, d),
              criterios(ctx, d),
              listas(ctx, d),
            ]
          : null,
      ];
  return [
    cabecalho(doc, "Change Impact Report"),
    h(
      "div",
      { class: "app-content" },
      h(
        "div",
        { class: "container-fluid", id: "relatorio-impacto", "data-schema": doc.schema_version },
        faixaOrigem(doc),
        todosIgnorados.length
          ? h(
              "div",
              { class: "alert alert-secondary small py-2", role: "note", id: "filtros-ignorados" },
              "Filtros ignorados: ",
              todosIgnorados.map(([k, v], i) => [i ? ", " : "", h("span", { class: "sdqe-mono", "data-ignorado": `${k}=${v}` }, `${k}=${v}`)]),
            )
          : null,
        h(
          "section",
          { class: "mb-4", "data-secao": "change_impact", "aria-labelledby": "titulo-ci" },
          h(
            "div",
            { class: "d-flex flex-wrap align-items-baseline gap-2 mb-3 border-bottom pb-2" },
            h("h2", { class: "fs-4 mb-0 me-auto", id: "titulo-ci" }, "Impacto de mudança"),
            h(
              "span",
              { class: "small d-flex flex-wrap gap-2" },
              h("a", { href: hrefRota("rastreabilidade") }, "Traceability Matrix"),
              h("a", { href: hrefRota("qualidade") }, "Quality Report"),
              h("a", { href: "#/overview" }, icone("bi-arrow-left"), " Voltar ao Overview"),
            ),
          ),
          corpo,
        ),
      ),
    ),
  ];
}

