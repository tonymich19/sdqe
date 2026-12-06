// Traceability Matrix (M4.2, #/rastreabilidade): requisito → critério → teste, a partir de
// requirement_coverage, com a conformidade e a rastreabilidade humana do mesmo critério em
// specification_compliance e os testes sem critério de test_pass_rate. Só copia campos do
// documento; os blocos visuais são os comuns do M4.1 (./relatorio).
import { h, icone, type Filho } from "../dom";
import { quebrasPorIndicador, type Quebra } from "../evidencias";
import type { IndicatorsDocument, Item } from "../gerado/contrato";
import { botaoPainel } from "../painel-lateral";
import { ESTADOS_COBERTURA, hrefRota, type Par } from "../rotas";
import { campo } from "./comum";
import { cabecalho, faixaOrigem } from "./overview";
import {
  abrirItem,
  barraFiltros,
  cabecalhoSecao,
  card,
  CONFORMIDADE,
  contagens,
  corpoItem,
  det,
  entradas,
  fixo,
  grafico,
  lerFiltros as lerFiltrosGenerico,
  lista,
  motivoDisponibilidade,
  motivos,
  ordenar,
  PARTES_GRAFICO,
  passaBusca,
  resumo,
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

void corpoItem; // o painel do item usa corpoItem por meio de abrirItem (CA-002 do M4.2)

export const TR = {
  associado: "Teste associado não comprova conformidade: o estado de conformidade de cada critério está na coluna Conformidade e no Quality Report.",
  semCriterio10: "O documento não traz os critérios de cada teste (contrato 1.0); a lista está no artefato de execução.",
  semTestesSemCriterio: "O documento não traz testes sem critério.",
  registroUsado: "registro humano usado no estado",
  inferida: "relação inferida pelo SDQE",
  confirmada: "relação confirmada por pessoa",
} as const;

export const COBERTURA: Record<string, { texto: string; icone: string; enfase: string }> = {
  coberto: { texto: "Coberto", icone: "bi-check-circle-fill", enfase: "text-success-emphasis" },
  coberto_parcial: { texto: "Parcialmente coberto", icone: "bi-circle-half", enfase: "text-warning-emphasis" },
  sem_teste: { texto: "Sem teste", icone: "bi-x-circle-fill", enfase: "text-danger-emphasis" },
  bloqueado_critical: { texto: "Bloqueado por Critical", icone: "bi-slash-circle", enfase: "text-body-secondary" },
  avaliacao_humana: { texto: "Avaliação humana", icone: "bi-person-check", enfase: "text-info-emphasis" },
  nao_medido: { texto: "Não medido", icone: "bi-dash-circle", enfase: "text-body-secondary" },
  nao_aplicavel: { texto: "Não se aplica", icone: "bi-dash-circle-dotted", enfase: "text-body-secondary" },
};

/** Regra REVISED do núcleo: só aprovado_humano e oficial são relação confirmada por pessoa. */
const CONFIRMADAS = ["aprovado_humano", "oficial"];
const INFERIDAS = ["experimental", "qualificada"];

const CONTAGENS: readonly [string, string, boolean][] = [
  ["covered", "Cobertos", false],
  ["partial", "Parciais", false],
  ["without_test", "Sem teste", false],
  ["blocked", "Bloqueados", false],
  ["manual", "Manuais", false],
  ["not_measured", "Não medidos", false],
  ["reviewed", "Cobertos com evidência revisada", false],
  ["exception", "Com exceção humana", false],
  ["eligible", "Elegíveis", false],
];

const DE_DETALHE = new Set(["requisito"]);

export function lerFiltros(doc: IndicatorsDocument, reconhecidos: readonly Par[]): { f: Filtros; ignorados: Par[] } {
  return lerFiltrosGenerico(doc, reconhecidos, DE_DETALHE);
}

const BASE = "/indicators/requirement_coverage";

function conformidadeDe(doc: IndicatorsDocument, id: string): { it: Item; i: number } | null {
  const its = doc.indicators.specification_compliance.items ?? [];
  const i = its.findIndex((x) => x.id === id);
  return i < 0 ? null : { it: its[i]!, i };
}

function usadoNoEstado(doc: IndicatorsDocument, id: string): boolean {
  const tr = conformidadeDe(doc, id)?.it.detail?.traceability;
  return Array.isArray(tr) && tr.some((x) => (x as { used_for_state?: unknown }).used_for_state === true);
}

function colunaTestes(it: Item, b: string): Filho {
  const d = it.detail;
  if (!d) return det(it, b, "tests");
  const mr = d.manual_result as Record<string, unknown> | null | undefined;
  const manual =
    mr && typeof mr === "object"
      ? h("div", { class: "text-break", "data-roteiro": "" }, icone("bi-person-lines-fill"), " roteiro ", valor(`${b}/detail/manual_result/path`, mr.path, "sdqe-mono"), " · ", valor(`${b}/detail/manual_result/status`, mr.status))
      : null;
  let testes: Filho;
  if ((d.unavailable_fields ?? []).includes("tests")) testes = fixo(T.indisponivel);
  else if (!Array.isArray(d.tests)) testes = det(it, b, "tests");
  else if (!d.tests.length) testes = manual ? null : fixo(T.vazia);
  else
    testes = (d.tests as Record<string, unknown>[]).map((t, j) =>
      h("div", { class: "text-break", "data-teste": String(t.test_id ?? "") }, valor(`${b}/detail/tests/${j}/name`, t.name, "sdqe-mono"), " · ", valor(`${b}/detail/tests/${j}/outcome`, t.outcome)),
    );
  return [testes, manual];
}

function colunaRelacao(ctx: Contexto, it: Item, b: string): Filho {
  const o = it.origin ?? null;
  const tipo = o === null ? null : CONFIRMADAS.includes(o) ? "confirmada" : INFERIDAS.includes(o) ? "inferida" : null;
  return [
    tipo
      ? h(
          "div",
          { class: `small ${tipo === "confirmada" ? "text-success-emphasis" : "text-body-secondary"}`, "data-relacao": tipo },
          icone(tipo === "confirmada" ? "bi-person-check-fill" : "bi-lightbulb"),
          ` ${tipo === "confirmada" ? TR.confirmada : TR.inferida}`,
        )
      : null,
    h("div", {}, valor(`${b}/origin`, o, "sdqe-mono"), it.evidence_level !== undefined && it.evidence_level !== null ? [" · ", valor(`${b}/evidence_level`, it.evidence_level, "sdqe-mono")] : null),
    ctx.v11 && usadoNoEstado(ctx.doc, it.id) ? h("div", { class: "small text-success-emphasis", "data-registro-usado": "" }, icone("bi-pen"), ` ${TR.registroUsado}`) : null,
  ];
}

function colunaConformidade(doc: IndicatorsDocument, id: string): Filho {
  const c = conformidadeDe(doc, id);
  if (!c) return h("span", { class: "text-body-secondary", title: "sem item de mesmo id em specification_compliance" }, T.naoAplica);
  const v = CONFORMIDADE[c.it.state] ?? { texto: c.it.state, icone: "bi-dash-circle", enfase: "" };
  return h(
    "a",
    { href: hrefRota("qualidade", { indicador: ["specification_compliance"], item: [id] }), class: `sdqe-selo text-nowrap ${v.enfase}`, "data-estado-de": `/indicators/specification_compliance/items/${c.i}/state`, "data-estado": c.it.state },
    icone(v.icone),
    v.texto,
  );
}

function blocoHumano(doc: IndicatorsDocument, id: string): Filho[] {
  const c = conformidadeDe(doc, id);
  if (!c?.it.detail) return [];
  const b = `/indicators/specification_compliance/items/${c.i}`;
  const corpo = entradas(doc, c.it, b, "traceability", "Rastreabilidade humana");
  return corpo ? [h("section", { class: "mt-3 border-top pt-2", "data-bloco": "rastreabilidade-humana" }, corpo)] : [];
}

function abrirCriterio(ctx: Contexto, i: number, it: Item, btn: HTMLElement | null): void {
  abrirItem(ctx.doc, `${BASE}/items/${i}`, it, btn, blocoHumano(ctx.doc, it.id));
}

function passa(ctx: Contexto, it: Item): boolean {
  const f = ctx.f;
  const estados = lista(f, "estado");
  const req = lista(f, "requisito");
  const rel = lista(f, "relacao");
  const o = it.origin ?? "";
  const tipo = CONFIRMADAS.includes(o) ? "confirmada" : INFERIDAS.includes(o) ? "inferida" : "";
  const testes = Array.isArray(it.detail?.tests) ? (it.detail!.tests as Record<string, unknown>[]).map((t) => String(t.name ?? "")).join("\n") : "";
  const buscaExtra = `${textoDetalhe(it.detail, "requirement_id")}\n${testes}`.toLowerCase();
  return (
    (!estados.length || estados.includes(it.state)) &&
    (!req.length || req.includes(textoDetalhe(it.detail, "requirement_id"))) &&
    (!rel.length || rel.includes(tipo)) &&
    (passaBusca(it, f.busca) || (!!f.busca && buscaExtra.includes(f.busca.toLowerCase())))
  );
}

function matriz(ctx: Contexto): HTMLElement {
  const ind = ctx.doc.indicators.requirement_coverage;
  const itens: Linha[] = (ind.items ?? []).map((it, i) => ({ i, it }));
  if (!itens.length) return card("Matriz requisito, critério e teste", semLinhas(T.semItens, null, motivoDisponibilidade("requirement_coverage", ind)), { "data-bloco": "matriz" });
  const filtrados = ordenar(
    itens.filter(({ it }) => passa(ctx, it)),
    ctx.f.ordem,
    ESTADOS_COBERTURA,
  );
  const v11 = ctx.v11;
  const corpo: HTMLElement[] = [];
  let grupoAtual: string | null = null;
  for (const { i, it } of filtrados) {
    const b = `${BASE}/items/${i}`;
    const req = v11 ? textoDetalhe(it.detail, "requirement_id") : "";
    if (v11 && req && req !== grupoAtual) {
      grupoAtual = req;
      corpo.push(
        h(
          "tr",
          { class: "table-light", "data-grupo": req },
          h("th", { colspan: "10", scope: "colgroup", class: "fw-semibold" }, campo("span", `${b}/detail/requirement_id`, req, "sdqe-mono"), " · ", det(it, b, "requirement_title")),
        ),
      );
    }
    const v = COBERTURA[it.state] ?? { texto: it.state, icone: "bi-dash-circle", enfase: "" };
    const d = it.detail;
    corpo.push(
      h(
        "tr",
        { "data-item": it.id, "data-linha-de": b },
        h("td", { class: "sdqe-mono text-nowrap" }, campo("span", `${b}/id`, it.id)),
        h("td", { "data-coluna": "texto", class: "text-break sdqe-col-texto" }, det(it, b, "text")),
        h("td", { "data-coluna": "estado" }, h("span", { class: `sdqe-selo text-nowrap ${v.enfase}`, "data-estado-de": `${b}/state`, "data-estado": it.state }, icone(v.icone), v.texto)),
        h("td", { "data-coluna": "testes", class: "small sdqe-col-id" }, colunaTestes(it, b)),
        h("td", { "data-coluna": "relacao", class: "small sdqe-col-id" }, colunaRelacao(ctx, it, b)),
        h("td", { "data-coluna": "extensao" }, det(it, b, "extent", true)),
        h("td", { "data-coluna": "abertas", class: "small sdqe-col-curta" }, det(it, b, "open_parts")),
        h(
          "td",
          { "data-coluna": "excecao", class: "small" },
          !d ? fixo(T.semDetalhe, "text-body-secondary small") : d.exception === true ? h("span", { class: "text-warning-emphasis", "data-excecao": "" }, icone("bi-person-exclamation"), ` ${T.excecao}`) : h("span", { class: "text-body-secondary" }, T.naoAplica),
        ),
        h("td", { "data-coluna": "conformidade" }, colunaConformidade(ctx.doc, it.id)),
        h("td", {}, botaoPainel("Detalhe", b, (btn) => abrirCriterio(ctx, i, it, btn))),
      ),
    );
  }
  const opcoesReq: [string, string][] = [];
  for (const { it } of itens) {
    const r = textoDetalhe(it.detail, "requirement_id");
    if (r && !opcoesReq.some(([x]) => x === r)) opcoesReq.push([r, r]);
  }
  return card(
    "Matriz requisito, critério e teste",
    [
      h("div", { class: "alert alert-info small py-2", role: "note", "data-aviso": "associado" }, icone("bi-info-circle"), " ", TR.associado),
      barraFiltros(ctx, "rc", [
        selectFiltro(ctx, "rc", "estado", "Estado de cobertura", ESTADOS_COBERTURA.map((e) => [e, COBERTURA[e]!.texto] as const)),
        ...(v11 ? [selectFiltro(ctx, "rc", "requisito", "Requisito", opcoesReq)] : []),
        selectFiltro(ctx, "rc", "relacao", "Relação", [
          ["inferida", "Inferida pelo SDQE"],
          ["confirmada", "Confirmada por pessoa"],
        ]),
      ]),
      filtrados.length
        ? tabela(
            "tabela-matriz",
            "Matriz requisito, critério e teste",
            ["Critério", "Texto", "Estado de cobertura", "Testes", "Relação", "Extensão", "Partes em aberto", "Exceção", "Conformidade", "Detalhe"],
            ctx.f.ordem,
            corpo,
          )
        : semLinhas(T.nenhumFiltro, "#/rastreabilidade"),
    ],
    { "data-bloco": "matriz" },
  );
}

function semCriterio(ctx: Contexto): HTMLElement {
  const t = ctx.doc.indicators.test_pass_rate;
  const tb = "/indicators/test_pass_rate";
  const n = t.counts?.without_criterion;
  const topo = h(
    "div",
    { class: "fs-4 fw-semibold mb-2" },
    typeof n === "number" ? campo("span", `${tb}/counts/without_criterion`, n) : h("span", { class: "sdqe-valor-na" }, "N/A"),
  );
  let corpo: Filho;
  if (!ctx.v11) corpo = h("p", { class: "small mb-0", "data-aviso": "sem-criterio-10", "data-fixo": "" }, TR.semCriterio10);
  else {
    const linhas = (t.items ?? []).map((it, i) => ({ it, i })).filter(({ it }) => it.kind === "teste" && Array.isArray(it.detail?.criterion_ids) && (it.detail!.criterion_ids as unknown[]).length === 0);
    corpo = linhas.length
      ? tabela(
          "tabela-sem-criterio",
          "Testes sem critério",
          ["Teste", "Nome", "Arquivo", "Resultado", "Detalhe"],
          null,
          linhas.map(({ it, i }) => {
            const b = `${tb}/items/${i}`;
            return h(
              "tr",
              { "data-item": it.id },
              h("td", { class: "sdqe-mono small text-break sdqe-col-id" }, campo("span", `${b}/id`, it.id)),
              h("td", { class: "text-break" }, det(it, b, "name", true)),
              h("td", { class: "text-break" }, det(it, b, "file", true)),
              h("td", {}, campo("span", `${b}/state`, it.state)),
              h("td", {}, botaoPainel("Detalhe", b, (btn) => abrirItem(ctx.doc, b, it, btn))),
            );
          }),
        )
      : h("p", { class: "small text-body-secondary mb-0" }, TR.semTestesSemCriterio);
  }
  return card("Testes sem critério", [topo, h("div", { class: "small sdqe-mono text-body-secondary mb-2" }, "test_pass_rate.counts.without_criterion"), corpo], { "data-bloco": "sem-criterio" });
}

/** Abre o painel do critério pedido no hash (item=<id>). */
export function abrirItemDoHash(doc: IndicatorsDocument, f: Filtros, quebras: readonly Quebra[] = []): boolean {
  if (!f.item) return false;
  const its = doc.indicators.requirement_coverage.items ?? [];
  const i = its.findIndex((x) => x.id === f.item);
  if (i < 0) return false;
  const b = `${BASE}/items/${i}`;
  const botao = Array.from(document.querySelectorAll<HTMLElement>("[data-painel-de]")).find((e) => e.dataset.painelDe === b) ?? null;
  const ctx: Contexto = { rota: "rastreabilidade", doc, f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
  abrirCriterio(ctx, i, its[i]!, botao);
  return true;
}

export function rastreabilidade(doc: IndicatorsDocument, quebras: readonly Quebra[], reconhecidos: readonly Par[], ignoradosRota: readonly Par[]): HTMLElement[] {
  const { f, ignorados } = lerFiltros(doc, reconhecidos);
  const todosIgnorados = [...ignoradosRota, ...ignorados];
  const ctx: Contexto = { rota: "rastreabilidade", doc, f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
  const ind = doc.indicators.requirement_coverage;
  const nome = "requirement_coverage" as const;
  return [
    cabecalho(doc, "Traceability Matrix"),
    h(
      "div",
      { class: "app-content" },
      h(
        "div",
        { class: "container-fluid", id: "relatorio-rastreabilidade", "data-schema": doc.schema_version },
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
          { class: "mb-4", "data-secao": nome, "aria-labelledby": "titulo-rc" },
          cabecalhoSecao(nome, ind, "titulo-rc", h("a", { href: hrefRota("qualidade") }, "Quality Report")),
          h(
            "div",
            { class: "row g-3 mb-3" },
            h("div", { class: "col-lg-4" }, resumo(ctx, nome, ind, "critérios elegíveis cobertos")),
            h(
              "div",
              { class: "col-lg-8" },
              contagens(ctx, nome, ind, CONTAGENS),
              grafico(nome, ind, PARTES_GRAFICO.requirement_coverage!, "Critérios por estado de cobertura", "grafico-rastreabilidade"),
            ),
          ),
          h("div", { class: "row g-3" }, h("div", { class: "col-lg-8" }, motivos(ctx, nome, ind)), h("div", { class: "col-lg-4" }, semCriterio(ctx))),
          matriz(ctx),
        ),
      ),
    ),
  ];
}
