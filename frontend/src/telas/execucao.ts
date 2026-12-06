// Test Execution Report (M4.3, #/execucao): resultado de cada teste de test_pass_rate, com a origem
// da falha e as revisões humanas do critério ligado (specification_compliance) e o histórico de
// testes críticos. Só copia campos do documento; os blocos visuais são os comuns (./relatorio).
import { h, icone, type Filho } from "../dom";
import { quebrasPorIndicador, type Quebra } from "../evidencias";
import type { IndicatorsDocument, Item } from "../gerado/contrato";
import { botaoPainel } from "../painel-lateral";
import { hrefRota, type Par } from "../rotas";
import { campo } from "./comum";
import { cabecalho, faixaOrigem } from "./overview";
import {
  abrirItem,
  barraFiltros,
  cabecalhoSecao,
  card,
  contagens,
  det,
  entradas,
  fixo,
  grafico,
  itemConformidade,
  lerFiltros as lerFiltrosGenerico,
  lista,
  motivoDisponibilidade,
  motivos,
  ordenar,
  PARTES_GRAFICO,
  passaBusca,
  resumo,
  seloConformidade,
  selectFiltro,
  semLinhas,
  T,
  tabela,
  textoDetalhe,
  valor,
  type Contexto,
  type Filtros,
  type Linha,
} from "./relatorio";

export const TE = {
  legenda: "Origem confirmada só por revisão humana usada no estado; origem provável é inferida pelo SDQE. O núcleo não classifica falha de ambiente.",
  confirmada: "confirmada por pessoa",
  inferida: "provável, inferida pelo SDQE",
  semClassificacao: "sem classificação",
  semHistorico: "O documento não traz histórico de testes críticos.",
  resolvido: "Resolvido",
  naoResolvido: "Não resolvido",
} as const;

export const RESULTADO: Record<string, { texto: string; icone: string; enfase: string }> = {
  passou: { texto: "Aprovado", icone: "bi-check-circle-fill", enfase: "text-success-emphasis" },
  falhou: { texto: "Reprovado", icone: "bi-x-circle-fill", enfase: "text-danger-emphasis" },
  nao_executou: { texto: "Não executado", icone: "bi-dash-circle", enfase: "text-warning-emphasis" },
};

/** Valores de origem que o núcleo grava (ConfirmedOrigin e FailureTriage.origin). */
export const ORIGEM: Record<string, string> = { codigo: "Produto (código)", teste: "Teste", spec: "Especificação" };

/** Ordem do filtro "estado" (RF-005): primeiro o que precisa de investigação. */
const ORDEM_RESULTADO = ["falhou", "nao_executou", "passou"];

const CONTAGENS: readonly [string, string, boolean][] = [
  ["passou", "Aprovados", false],
  ["falhou", "Reprovados", false],
  ["nao_executou", "Não executados", false],
  ["total", "Total", false],
  ["without_criterion", "Sem critério", false],
  ["manual_passou", "Roteiros manuais aprovados", false],
  ["manual_falhou", "Roteiros manuais reprovados", false],
  ["manual_pendente", "Roteiros manuais pendentes", false],
];

const DE_DETALHE = new Set(["criterio", "origem"]);
const BASE = "/indicators/test_pass_rate";
const SC = "/indicators/specification_compliance";

export function lerFiltros(doc: IndicatorsDocument, reconhecidos: readonly Par[]): { f: Filtros; ignorados: Par[] } {
  return lerFiltrosGenerico(doc, reconhecidos, DE_DETALHE);
}

function criterios(it: Item): string[] {
  const c = it.detail?.criterion_ids;
  return Array.isArray(c) ? c.filter((x): x is string => typeof x === "string") : [];
}

interface Origem {
  criterio: string;
  tipo: "confirmada" | "inferida" | "sem";
  valor: string | null;
  ptr: string | null;
}

/** Origem de cada critério de um teste reprovado (RF-003): revisão usada no estado, senão a provável. */
function origens(doc: IndicatorsDocument, it: Item): Origem[] {
  if (it.state !== "falhou") return [];
  const out: Origem[] = [];
  for (const cid of criterios(it)) {
    const c = itemConformidade(doc, cid);
    if (!c) continue;
    const revs = Array.isArray(c.it.detail?.failure_reviews) ? (c.it.detail!.failure_reviews as Record<string, unknown>[]) : [];
    const j = revs.findIndex((r) => r.used_for_state === true && r.item === it.id && typeof r.confirmed_origin === "string");
    if (j >= 0) out.push({ criterio: cid, tipo: "confirmada", valor: revs[j]!.confirmed_origin as string, ptr: `${SC}/items/${c.i}/detail/failure_reviews/${j}/confirmed_origin` });
    else if (c.it.probable_origin) out.push({ criterio: cid, tipo: "inferida", valor: c.it.probable_origin, ptr: `${SC}/items/${c.i}/probable_origin` });
    else out.push({ criterio: cid, tipo: "sem", valor: null, ptr: null });
  }
  return out.length ? out : [{ criterio: "", tipo: "sem", valor: null, ptr: null }];
}

function colunaOrigem(ctx: Contexto, it: Item): Filho {
  if (!it.detail) return fixo(T.semDetalhe, "text-body-secondary small");
  if (it.state !== "falhou") return h("span", { class: "text-body-secondary" }, T.naoAplica);
  const os = origens(ctx.doc, it);
  if (os.every((o) => o.tipo === "sem")) return fixo(TE.semClassificacao);
  return os.map((o) =>
    o.tipo === "sem"
      ? h("div", { "data-origem": "sem", "data-criterio": o.criterio }, fixo(TE.semClassificacao))
      : h(
          "div",
          { class: `small ${o.tipo === "confirmada" ? "text-success-emphasis" : "text-body-secondary"}`, "data-origem": o.tipo, "data-criterio": o.criterio },
          icone(o.tipo === "confirmada" ? "bi-person-check-fill" : "bi-lightbulb"),
          ` ${o.tipo === "confirmada" ? TE.confirmada : TE.inferida}: `,
          ORIGEM[o.valor!] ?? "",
          " ",
          valor(o.ptr!, o.valor, `sdqe-mono${o.tipo === "inferida" ? " sdqe-inferido" : ""}`),
        ),
  );
}

function colunaCriterios(it: Item, b: string): Filho {
  const d = it.detail;
  if (!d || (d.unavailable_fields ?? []).includes("criterion_ids") || !Array.isArray(d.criterion_ids) || !d.criterion_ids.length) return det(it, b, "criterion_ids", true);
  return (d.criterion_ids as unknown[]).map((c, j) =>
    h("div", {}, h("a", { href: hrefRota("rastreabilidade", { item: [String(c)] }), class: "sdqe-mono" }, campo("span", `${b}/detail/criterion_ids/${j}`, String(c)))),
  );
}

function colunaQualidade(it: Item, b: string): Filho {
  const d = it.detail;
  if (!d || (d.unavailable_fields ?? []).includes("quality") || !(`quality` in d) || d.quality === null) return det(it, b, "quality");
  const q = d.quality as Record<string, unknown>;
  const defeitos = Array.isArray(q.defects) ? (q.defects as Record<string, unknown>[]) : [];
  return [
    h("div", {}, valor(`${b}/detail/quality/level`, q.level ?? null, "sdqe-mono")),
    defeitos.map((x, j) => h("div", { class: "small text-warning-emphasis", "data-defeito": String(x.code ?? "") }, icone("bi-exclamation-triangle"), " ", valor(`${b}/detail/quality/defects/${j}/code`, x.code ?? null, "sdqe-mono"))),
  ];
}

function colunaDuracao(it: Item, b: string): Filho {
  const d = it.detail;
  if (!d || typeof d.duration_s !== "number") return det(it, b, "duration_s");
  return [valor(`${b}/detail/duration_s`, d.duration_s, "sdqe-mono"), " s"];
}

/** Bloco do painel (RF-003): conformidade, origem e revisões de falha de cada critério do teste. */
function blocoFalha(doc: IndicatorsDocument, it: Item): Filho[] {
  const secoes = criterios(it)
    .map((cid) => ({ cid, c: itemConformidade(doc, cid) }))
    .filter((x) => x.c?.it.detail)
    .map(({ cid, c }) => {
      const b = `${SC}/items/${c!.i}`;
      const inf = new Set(c!.it.inferred_fields ?? []);
      return h(
        "section",
        { class: "mb-2", "data-criterio": cid },
        h("h4", { class: "fs-6 mt-2 d-flex flex-wrap gap-2 align-items-center" }, h("span", { class: "sdqe-mono" }, cid), seloConformidade(doc, cid)),
        h(
          "dl",
          { class: "row mb-1" },
          h("dt", { class: "col-5 sdqe-mono fw-normal" }, "probable_origin"),
          h("dd", { class: "col-7 mb-1" }, valor(`${b}/probable_origin`, c!.it.probable_origin ?? null, inf.has("probable_origin") ? "sdqe-mono sdqe-inferido" : "sdqe-mono"), inf.has("probable_origin") ? h("span", { class: "small text-body-secondary" }, ` (${TE.inferida})`) : null),
          h("dt", { class: "col-5 sdqe-mono fw-normal" }, "confirmed_origin"),
          h("dd", { class: "col-7 mb-1" }, valor(`${b}/confirmed_origin`, c!.it.confirmed_origin ?? null, "sdqe-mono")),
        ),
        entradas(doc, c!.it, b, "failure_reviews", "Revisões de falha"),
      );
    });
  return secoes.length ? [h("section", { class: "mt-3 border-top pt-2", "data-bloco": "falha-revisoes" }, h("h3", { class: "fs-6" }, "Falha e revisões humanas"), secoes)] : [];
}

function abrirTeste(ctx: Contexto, i: number, it: Item, btn: HTMLElement | null): void {
  abrirItem(ctx.doc, `${BASE}/items/${i}`, it, btn, blocoFalha(ctx.doc, it));
}

function passa(ctx: Contexto, it: Item): boolean {
  const f = ctx.f;
  const estados = lista(f, "estado");
  const crit = lista(f, "criterio");
  const orig = lista(f, "origem");
  const valores = origens(ctx.doc, it).map((o) => o.valor ?? "sem_classificacao");
  const extra = ["name", "file"].map((k) => textoDetalhe(it.detail, k)).join("\n").toLowerCase();
  return (
    (!estados.length || estados.includes(it.state)) &&
    (!crit.length || criterios(it).some((c) => crit.includes(c))) &&
    (!orig.length || valores.some((v) => orig.includes(v))) &&
    (passaBusca(it, f.busca) || (!!f.busca && extra.includes(f.busca.toLowerCase())))
  );
}

function testes(ctx: Contexto): HTMLElement {
  const ind = ctx.doc.indicators.test_pass_rate;
  const itens: Linha[] = (ind.items ?? []).map((it, i) => ({ i, it }));
  if (!itens.length) return card("Testes executados", semLinhas(T.semItens, null, motivoDisponibilidade("test_pass_rate", ind)), { "data-bloco": "testes" });
  const filtrados = ordenar(
    itens.filter(({ it }) => passa(ctx, it)),
    ctx.f.ordem,
    ORDEM_RESULTADO,
  );
  const linhas = filtrados.map(({ i, it }) => {
    const b = `${BASE}/items/${i}`;
    const v = RESULTADO[it.state] ?? { texto: it.state, icone: "bi-dash-circle", enfase: "" };
    return h(
      "tr",
      { "data-item": it.id, "data-linha-de": b },
      h("td", { class: "sdqe-mono small text-break sdqe-col-curta" }, campo("span", `${b}/id`, it.id)),
      h("td", { "data-coluna": "nome", class: "small text-break sdqe-col-curta" }, det(it, b, "name")),
      h("td", { "data-coluna": "arquivo", class: "small text-break sdqe-mono" }, det(it, b, "file")),
      h("td", { "data-coluna": "estado" }, h("span", { class: `sdqe-selo text-nowrap ${v.enfase}`, "data-estado-de": `${b}/state`, "data-estado": it.state }, icone(v.icone), v.texto)),
      h("td", { "data-coluna": "duracao", class: "small text-nowrap" }, colunaDuracao(it, b)),
      h("td", { "data-coluna": "mensagem", class: "small text-break sdqe-col-curta" }, det(it, b, "message")),
      h("td", { "data-coluna": "criterios", class: "small" }, colunaCriterios(it, b)),
      h("td", { "data-coluna": "qualidade", class: "small" }, colunaQualidade(it, b)),
      h("td", { "data-coluna": "origem", class: "small sdqe-col-curta" }, colunaOrigem(ctx, it)),
      h("td", {}, botaoPainel("Detalhe", b, (btn) => abrirTeste(ctx, i, it, btn))),
    );
  });
  const opcoesCrit: [string, string][] = [];
  for (const { it } of itens) for (const c of criterios(it)) if (!opcoesCrit.some(([x]) => x === c)) opcoesCrit.push([c, c]);
  return card(
    "Testes executados",
    [
      h("div", { class: "alert alert-info small py-2", role: "note", "data-aviso": "origem" }, icone("bi-info-circle"), " ", TE.legenda),
      barraFiltros(ctx, "tp", [
        selectFiltro(ctx, "tp", "estado", "Resultado", ORDEM_RESULTADO.map((e) => [e, RESULTADO[e]!.texto] as const)),
        ...(ctx.v11
          ? [
              selectFiltro(ctx, "tp", "criterio", "Critério", opcoesCrit),
              selectFiltro(ctx, "tp", "origem", "Origem da falha", [...Object.entries(ORIGEM), ["sem_classificacao", "Sem classificação"]]),
            ]
          : []),
      ]),
      filtrados.length
        ? tabela("tabela-testes", "Testes executados", ["Teste", "Nome", "Arquivo", "Resultado", "Duração", "Mensagem", "Critérios", "Qualidade", "Origem da falha", "Detalhe"], ctx.f.ordem, linhas)
        : semLinhas(T.nenhumFiltro, "#/execucao"),
    ],
    { "data-bloco": "testes" },
  );
}

function historico(ctx: Contexto): HTMLElement {
  const hs = ctx.doc.indicators.test_pass_rate.critical_history ?? [];
  const corpo = hs.length
    ? tabela(
        "tabela-historico",
        "Histórico de testes críticos",
        ["Execução", "Fim", "Testes", "Situação", "Resolução"],
        null,
        hs.map((x, i) => {
          const b = `${BASE}/critical_history/${i}`;
          return h(
            "tr",
            { "data-run": x.run_id },
            h("td", { class: "sdqe-mono small text-nowrap" }, campo("span", `${b}/run_id`, x.run_id)),
            h("td", { class: "sdqe-mono small text-nowrap" }, valor(`${b}/finished_at`, x.finished_at ?? null)),
            h("td", { class: "small sdqe-col-id" }, x.items.map((t, j) => h("div", { class: "sdqe-mono text-break" }, campo("span", `${b}/items/${j}`, t)))),
            h(
              "td",
              {},
              h("span", { class: `sdqe-selo text-nowrap ${x.resolved ? "text-success-emphasis" : "text-danger-emphasis"}`, "data-estado-de": `${b}/resolved`, "data-estado": String(x.resolved) }, icone(x.resolved ? "bi-check-circle" : "bi-exclamation-circle"), x.resolved ? TE.resolvido : TE.naoResolvido),
            ),
            h(
              "td",
              { class: "small" },
              x.resolution
                ? [valor(`${b}/resolution/kind`, x.resolution.kind, "sdqe-mono"), " · ", valor(`${b}/resolution/run_id`, x.resolution.run_id, "sdqe-mono")]
                : h("span", { class: "text-body-secondary" }, T.naoAplica),
            ),
          );
        }),
      )
    : h("p", { class: "small text-body-secondary mb-0" }, TE.semHistorico);
  return card("Histórico de testes críticos", corpo, { "data-bloco": "historico-criticos" });
}

/** Abre o painel do teste pedido no hash (item=<id>). */
export function abrirItemDoHash(doc: IndicatorsDocument, f: Filtros, quebras: readonly Quebra[] = []): boolean {
  if (!f.item) return false;
  const its = doc.indicators.test_pass_rate.items ?? [];
  const i = its.findIndex((x) => x.id === f.item);
  if (i < 0) return false;
  const b = `${BASE}/items/${i}`;
  const botao = Array.from(document.querySelectorAll<HTMLElement>("[data-painel-de]")).find((e) => e.dataset.painelDe === b) ?? null;
  const ctx: Contexto = { rota: "execucao", doc, f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
  abrirTeste(ctx, i, its[i]!, botao);
  return true;
}

export function execucao(doc: IndicatorsDocument, quebras: readonly Quebra[], reconhecidos: readonly Par[], ignoradosRota: readonly Par[]): HTMLElement[] {
  const { f, ignorados } = lerFiltros(doc, reconhecidos);
  const todosIgnorados = [...ignoradosRota, ...ignorados];
  const ctx: Contexto = { rota: "execucao", doc, f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
  const ind = doc.indicators.test_pass_rate;
  const nome = "test_pass_rate" as const;
  return [
    cabecalho(doc, "Test Execution Report"),
    h(
      "div",
      { class: "app-content" },
      h(
        "div",
        { class: "container-fluid", id: "relatorio-execucao", "data-schema": doc.schema_version },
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
          { class: "mb-4", "data-secao": nome, "aria-labelledby": "titulo-tp" },
          cabecalhoSecao(nome, ind, "titulo-tp", [h("a", { href: hrefRota("qualidade") }, "Quality Report"), h("a", { href: hrefRota("rastreabilidade") }, "Traceability Matrix")]),
          h(
            "div",
            { class: "row g-3 mb-3" },
            h("div", { class: "col-lg-4" }, resumo(ctx, nome, ind, "testes passaram")),
            h("div", { class: "col-lg-8" }, contagens(ctx, nome, ind, CONTAGENS), grafico(nome, ind, PARTES_GRAFICO.test_pass_rate!, "Testes por resultado", "grafico-execucao")),
          ),
          motivos(ctx, nome, ind),
          historico(ctx),
          testes(ctx),
        ),
      ),
    ),
  ];
}
