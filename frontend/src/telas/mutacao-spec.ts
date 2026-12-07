// Specification Mutation Report (M4.4, #/mutacao-spec): mutantes de specification_mutation_score,
// com estados por operador, a explicação da diferença entre mutação de código e de especificação
// e os avisos de sobrevivente e de alegação de equivalência da IA. Só copia campos do documento;
// os blocos visuais são os comuns (./relatorio).
import { h, icone, type Filho } from "../dom";
import { quebrasPorIndicador, type Quebra } from "../evidencias";
import type { IndicatorsDocument, Item } from "../gerado/contrato";
import { botaoPainel } from "../painel-lateral";
import { ESTADOS_MUTANTE, hrefRota, type Par } from "../rotas";
import { LACUNA } from "../selecionar";
import { campo } from "./comum";
import { cabecalho, faixaOrigem } from "./overview";
import {
  abrirItem,
  barraFiltros,
  cabecalhoSecao,
  card,
  contagens,
  det,
  distintos,
  fixo,
  grafico,
  lerFiltros as lerFiltrosGenerico,
  lista,
  motivoDisponibilidade,
  motivos,
  MUTACAO,
  ordenar,
  PARTES_GRAFICO,
  passaBusca,
  porOperador,
  resumo,
  selectFiltro,
  semLinhas,
  T,
  tabela,
  textoDetalhe,
  type Contexto,
  type Filtros,
  type Linha,
} from "./relatorio";

export const TM = {
  codigo: "Mutação de código altera o programa e verifica se os testes percebem a mudança.",
  spec: "Mutação de especificação altera o texto de um critério, aplica uma implementação experimental que obedece à regra mutada e roda os mesmos testes, sem mudar nenhum resultado esperado.",
  score: "O score é calculado pelo núcleo só com Killed e Survived e é informativo; os demais estados ficam fora do denominador.",
  alegacao: "Equivalência alegada pela IA, pendente de decisão humana: não conta como Equivalent.",
  revisao: "Revisão humana necessária",
} as const;

/** Descrição de cada estado, tirada de docs/decisoes-de-implementacao.md (D-44-04). */
export const ESTADOS_EXPLICADOS: readonly [string, string][] = [
  ["Killed", "um teste ligado ao critério, que passava, falhou"],
  ["Survived", "todos os testes passaram com a regra mutada"],
  ["Invalid", "a implementação mutante falta, foi recusada ou não compila, ou os testes do critério não executaram"],
  ["Equivalent", "só por decisão humana"],
  ["Indeterminado", "a spec original não decide o caso; só por pessoa"],
  ["Não medido", "não há teste ligado ao critério"],
  ["sem_classificacao", "mutante sem estado (por exemplo, tempo esgotado ou falha fora do critério); fica fora do score"],
];

const DE_DETALHE = new Set(["operador", "requisito", "criterio"]);
const NOME = "specification_mutation_score" as const;
const BASE = `/indicators/${NOME}`;

export function lerFiltros(doc: IndicatorsDocument, reconhecidos: readonly Par[]): { f: Filtros; ignorados: Par[] } {
  return lerFiltrosGenerico(doc, reconhecidos, DE_DETALHE);
}

function explicacao(): HTMLElement {
  return card(
    "Mutação de código × mutação de especificação",
    [
      h("p", { class: "mb-1" }, TM.codigo),
      h("p", { class: "mb-2" }, TM.spec),
      h(
        "dl",
        { class: "row small mb-2" },
        ESTADOS_EXPLICADOS.map(([e, d]) => [h("dt", { class: "col-sm-3 sdqe-mono fw-semibold", "data-estado-explicado": e }, e), h("dd", { class: "col-sm-9 mb-1" }, d)]),
      ),
      h("p", { class: "small text-body-secondary mb-0" }, TM.score, " ", h("a", { href: hrefRota("qualidade", { indicador: ["code_mutation_score"] }) }, "Ver a mutação de código no Quality Report")),
    ],
    { "data-bloco": "explicacao" },
  );
}

function colunaAlteracao(it: Item, b: string): Filho {
  if (!it.detail) return fixo(T.semDetalhe, "text-body-secondary small");
  return [
    h("div", { class: "text-break" }, h("span", { class: "text-body-secondary" }, "Original: "), det(it, b, "original_text")),
    h("div", { class: "text-break" }, h("span", { class: "text-body-secondary" }, "Mutado: "), h("ins", {}, det(it, b, "mutated_text"))),
    h("div", { class: "text-break text-body-secondary fst-italic" }, det(it, b, "rationale")),
  ];
}

function colunaEstado(it: Item, b: string): Filho {
  const sobre = it.state === "Survived";
  return [
    h("span", { class: `sdqe-selo text-nowrap${sobre ? " text-warning-emphasis" : ""}`, "data-estado-de": `${b}/state`, "data-estado": it.state }, icone(sobre ? "bi-search" : "bi-check2"), campo("span", `${b}/state`, it.state)),
    sobre ? h("div", { class: "small text-warning-emphasis", "data-lacuna": "" }, LACUNA) : null,
    it.equivalence_claim_pending === true ? h("div", { class: "small text-body-secondary", "data-alegacao": "" }, icone("bi-robot"), ` ${TM.alegacao}`) : null,
  ];
}

function colunaObservacao(it: Item, b: string): Filho {
  const d = it.detail;
  if (!d) return fixo(T.semDetalhe, "text-body-secondary small");
  const out: Filho[] = [];
  if (it.state === "Invalid") out.push(h("div", { class: "sdqe-mono text-break" }, det(it, b, "invalid_reason")));
  if (it.state === "Equivalent") out.push(h("div", { class: "text-break" }, det(it, b, "equivalence_justification")));
  if (d.needs_human_review === true) out.push(h("div", { class: "text-warning-emphasis", "data-revisao-humana": "" }, icone("bi-person-exclamation"), ` ${TM.revisao}`));
  return out.length ? out : h("span", { class: "text-body-secondary" }, T.naoAplica);
}

function colunaCriterio(it: Item, b: string): Filho {
  const c = it.detail?.criterion_id;
  if (typeof c !== "string" || (it.detail?.unavailable_fields ?? []).includes("criterion_id")) return det(it, b, "criterion_id", true);
  return h("a", { href: hrefRota("rastreabilidade", { item: [c] }), class: "sdqe-mono" }, campo("span", `${b}/detail/criterion_id`, c));
}

function passa(ctx: Contexto, it: Item): boolean {
  const f = ctx.f;
  const est = lista(f, "estado");
  const igual = (chave: string, campoDetalhe: string) => !lista(f, chave).length || lista(f, chave).includes(textoDetalhe(it.detail, campoDetalhe));
  const extra = ["original_text", "mutated_text", "rationale"].map((k) => textoDetalhe(it.detail, k)).join("\n").toLowerCase();
  return (
    (!est.length || est.includes(it.state)) &&
    igual("operador", "operator") &&
    igual("requisito", "requirement_id") &&
    igual("criterio", "criterion_id") &&
    (passaBusca(it, f.busca) || (!!f.busca && extra.includes(f.busca.toLowerCase())))
  );
}

function mutantes(ctx: Contexto): HTMLElement {
  const ind = ctx.doc.indicators[NOME];
  const itens: Linha[] = (ind.items ?? []).map((it, i) => ({ i, it }));
  if (!itens.length) return card("Mutantes da especificação", semLinhas(T.semItens, null, motivoDisponibilidade(NOME, ind)), { "data-bloco": "mutantes" });
  const filtrados = ordenar(
    itens.filter(({ it }) => passa(ctx, it)),
    ctx.f.ordem,
    ESTADOS_MUTANTE,
  );
  const linhas = filtrados.map(({ i, it }) => {
    const b = `${BASE}/items/${i}`;
    return h(
      "tr",
      { "data-item": it.id, "data-linha-de": b },
      h("td", { class: "sdqe-mono small text-break sdqe-col-curta" }, campo("span", `${b}/id`, it.id)),
      h("td", { "data-coluna": "requisito", class: "small" }, det(it, b, "requirement_id", true)),
      h("td", { "data-coluna": "criterio", class: "small" }, colunaCriterio(it, b)),
      h("td", { "data-coluna": "operador", class: "small sdqe-mono text-break" }, det(it, b, "operator")),
      h("td", { "data-coluna": "alteracao", class: "small sdqe-col-texto" }, colunaAlteracao(it, b)),
      h("td", { "data-coluna": "testes", class: "small text-break" }, det(it, b, "killing_tests", true)),
      h("td", { "data-coluna": "estado", class: "small sdqe-col-curta" }, colunaEstado(it, b)),
      h("td", { "data-coluna": "observacao", class: "small" }, colunaObservacao(it, b)),
      h("td", {}, botaoPainel("Detalhe", b, (btn) => abrirItem(ctx.doc, b, it, btn))),
    );
  });
  return card(
    "Mutantes da especificação",
    [
      barraFiltros(ctx, "sm", [
        selectFiltro(ctx, "sm", "estado", "Estado", ESTADOS_MUTANTE.map((e) => [e, e] as const)),
        ...(ctx.v11
          ? [
              selectFiltro(ctx, "sm", "operador", "Operador", distintos(itens, "operator")),
              selectFiltro(ctx, "sm", "requisito", "Requisito", distintos(itens, "requirement_id")),
              selectFiltro(ctx, "sm", "criterio", "Critério", distintos(itens, "criterion_id")),
            ]
          : []),
      ]),
      filtrados.length
        ? tabela("tabela-mutantes-spec", "Mutantes da especificação", ["Mutante", "Requisito", "Critério", "Operador", "Alteração", "Testes que detectaram", "Estado", "Observação", "Detalhe"], ctx.f.ordem, linhas)
        : semLinhas(T.nenhumFiltro, "#/mutacao-spec"),
    ],
    { "data-bloco": "mutantes" },
  );
}

/** Abre o painel do mutante pedido no hash (item=<id>). */
export function abrirItemDoHash(doc: IndicatorsDocument, f: Filtros): boolean {
  if (!f.item) return false;
  const its = doc.indicators[NOME].items ?? [];
  const i = its.findIndex((x) => x.id === f.item);
  if (i < 0) return false;
  const b = `${BASE}/items/${i}`;
  const botao = Array.from(document.querySelectorAll<HTMLElement>("[data-painel-de]")).find((e) => e.dataset.painelDe === b) ?? null;
  abrirItem(doc, b, its[i]!, botao);
  return true;
}

export function mutacaoSpec(doc: IndicatorsDocument, quebras: readonly Quebra[], reconhecidos: readonly Par[], ignoradosRota: readonly Par[]): HTMLElement[] {
  const { f, ignorados } = lerFiltros(doc, reconhecidos);
  const todosIgnorados = [...ignoradosRota, ...ignorados];
  const ctx: Contexto = { rota: "mutacao-spec", doc, f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
  const ind = doc.indicators[NOME];
  return [
    cabecalho(doc, "Specification Mutation Report"),
    h(
      "div",
      { class: "app-content" },
      h(
        "div",
        { class: "container-fluid", id: "relatorio-mutacao-spec", "data-schema": doc.schema_version },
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
          { class: "mb-4", "data-secao": NOME, "aria-labelledby": "titulo-sm" },
          cabecalhoSecao(NOME, ind, "titulo-sm", [h("a", { href: hrefRota("qualidade") }, "Quality Report"), h("a", { href: hrefRota("rastreabilidade") }, "Traceability Matrix")]),
          explicacao(),
          h(
            "div",
            { class: "row g-3 mb-3" },
            h("div", { class: "col-lg-4" }, resumo(ctx, NOME, ind, "mutantes pontuáveis mortos")),
            h("div", { class: "col-lg-8" }, contagens(ctx, NOME, ind, [...MUTACAO.map(([k, r]) => [k, r, false] as const), ["total", "Total", false]]), grafico(NOME, ind, PARTES_GRAFICO[NOME]!, "Mutantes por estado", "grafico-mutacao-spec")),
          ),
          porOperador(ctx, NOME, "tabela-operadores-spec"),
          motivos(ctx, NOME, ind),
          mutantes(ctx),
        ),
      ),
    ),
  ];
}
