// Quality Report (M4.1, #/qualidade): Specification Quality, Specification Compliance e Code
// Mutation. Lê o documento indicators 1.0 ou 1.1 e só copia campos: nenhum indicador, percentual,
// contagem ou decisão é calculado aqui. Todo número leva o JSON Pointer em data-campo. Os blocos
// comuns aos relatórios do M4 estão em ./relatorio.
import { h, icone, type Filho } from "../dom";
import { quebrasPorIndicador, type Quebra } from "../evidencias";
import type { IndicatorsDocument } from "../gerado/contrato";
import { ESTADOS_CONFORMIDADE, ESTADOS_MUTANTE, hrefRota, SEVERIDADES, type Par } from "../rotas";
import { LACUNA, ponteiro, type Indicador } from "../selecionar";
import { botaoPainel } from "../painel-lateral";
import { campo } from "./comum";
import { cabecalho, faixaOrigem } from "./overview";
import {
  abrirItem,
  barraFiltros,
  cabecalhoSecao as cabecalhoGenerico,
  card,
  codigos,
  contagens,
  det,
  distintos,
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

export { compararIds, corpoItem, PARTES_GRAFICO, T } from "./relatorio";

export const SECOES = ["specification_quality", "specification_compliance", "code_mutation_score"] as const;
export type Secao = (typeof SECOES)[number];
const CURTO: Record<Secao, string> = { specification_quality: "sq", specification_compliance: "sc", code_mutation_score: "cm" };

const CONFORMIDADE: Record<string, { texto: string; icone: string; enfase: string }> = {
  conforme: { texto: "Conformidade comprovada", icone: "bi-check-circle-fill", enfase: "text-success-emphasis" },
  indicio_conformidade: { texto: "Indício de conformidade", icone: "bi-flask", enfase: "text-info-emphasis" },
  conforme_parcial: { texto: "Conformidade parcial", icone: "bi-circle-half", enfase: "text-info-emphasis" },
  nao_conforme_confirmado: { texto: "Não conformidade confirmada", icone: "bi-x-octagon-fill", enfase: "text-danger-emphasis" },
  falha_em_investigacao: { texto: "Falha em investigação", icone: "bi-search", enfase: "text-warning-emphasis" },
  nao_verificado: { texto: "Não verificado", icone: "bi-question-circle", enfase: "text-body-secondary" },
};
const SEVERIDADE: Record<string, { icone: string; enfase: string }> = {
  Critical: { icone: "bi-x-octagon-fill", enfase: "text-danger-emphasis" },
  Warning: { icone: "bi-exclamation-triangle-fill", enfase: "text-warning-emphasis" },
  Info: { icone: "bi-info-circle", enfase: "text-info-emphasis" },
};
const MUTACAO: readonly [string, string][] = [
  ["killed", "Killed"],
  ["survived", "Survived"],
  ["invalid", "Invalid"],
  ["equivalent", "Equivalent"],
  ["indeterminate", "Indeterminado"],
  ["not_measured", "Não medido"],
  ["unclassified", "sem_classificacao"],
];
const CONTAGENS_QUALIDADE: readonly [string, string, boolean][] = [
  ["criteria", "Critérios", false],
  ["blocked", "Critérios bloqueados", false],
  ["alerts", "Alertas", false],
  ["critical", "Critical", true],
  ["warning", "Warning", true],
  ["info", "Info", true],
  ["critical_problems", "Problemas Critical do motor", true],
];

const DE_DETALHE = new Set(["codigo", "canal", "operador", "tipo:bloqueado"]);

/** Filtros do Quality Report; em documento 1.0 os filtros do detalhe viram ignorados. */
export function lerFiltros(doc: IndicatorsDocument, reconhecidos: readonly Par[]): { f: Filtros; ignorados: Par[] } {
  return lerFiltrosGenerico(doc, reconhecidos, DE_DETALHE);
}

const TITULO: Record<Secao, string> = {
  specification_quality: "Specification Quality",
  specification_compliance: "Specification Compliance",
  code_mutation_score: "Code Mutation",
};

function cabecalhoSecao(nome: Secao, ind: Indicador): HTMLElement {
  return cabecalhoGenerico(
    nome,
    ind,
    `titulo-${CURTO[nome]}`,
    SECOES.filter((s) => s !== nome).map((s) => h("a", { href: hrefRota("qualidade", { indicador: [s] }) }, TITULO[s])),
  );
}

// ------------------------------------------------------------------ Specification Quality

function secaoQualidade(ctx: Contexto): HTMLElement {
  const nome = "specification_quality" as const;
  const base = `/indicators/${nome}`;
  const ind = ctx.doc.indicators[nome];
  const itens: Linha[] = (ind.items ?? []).map((it, i) => ({ i, it }));
  const alertas = itens.filter((l) => l.it.kind === "alerta");
  const bloqueados = itens.filter((l) => l.it.kind === "criterio" && l.it.state === "bloqueado");
  const { f } = ctx;
  const mostrarAlertas = !lista(f, "tipo").length || lista(f, "tipo").includes("alerta");
  const mostrarBloq = !lista(f, "tipo").length || lista(f, "tipo").includes("bloqueado");

  const filtrados = ordenar(
    alertas.filter(
      ({ it }) =>
        (!lista(f, "severidade").length || lista(f, "severidade").includes(it.state)) &&
        (!lista(f, "codigo").length || lista(f, "codigo").includes(textoDetalhe(it.detail, "code"))) &&
        (!lista(f, "canal").length || lista(f, "canal").includes(textoDetalhe(it.detail, "source"))) &&
        passaBusca(it, f.busca),
    ),
    f.ordem,
    SEVERIDADES,
  );
  const linhaAlerta = ({ i, it }: Linha) => {
    const b = `${base}/items/${i}`;
    const sv = SEVERIDADE[it.state] ?? { icone: "bi-dash-circle", enfase: "" };
    const r = it.detail?.reclassification as Record<string, unknown> | null | undefined;
    const rb = `${b}/detail/reclassification`;
    const reclass =
      r && typeof r === "object"
        ? h(
            "div",
            { class: "sdqe-marcador mt-1 d-inline-flex flex-wrap gap-1", "data-reclassificacao": "" },
            icone("bi-person-check"),
            `${T.reclassificado}: `,
            valor(`${rb}/to`, r.to),
            " · ",
            valor(`${rb}/by`, r.by),
            " · ",
            valor(`${rb}/on`, r.on, "sdqe-mono"),
            " · ",
            valor(`${rb}/origin`, r.origin, "sdqe-mono"),
          )
        : null;
    return h(
      "tr",
      { "data-item": it.id, "data-linha-de": b },
      h("td", { class: "sdqe-mono text-nowrap" }, campo("span", `${b}/id`, it.id)),
      h("td", {}, h("span", { class: `sdqe-selo text-nowrap ${sv.enfase}`, "data-estado-de": `${b}/state`, "data-estado": it.state }, icone(sv.icone), campo("span", `${b}/state`, it.state)), reclass),
      h("td", { "data-coluna": "codigo" }, det(it, b, "code", true)),
      h("td", { "data-coluna": "canal" }, det(it, b, "source", true)),
      h("td", { "data-coluna": "requisito" }, det(it, b, "requirement_id", true)),
      h("td", { "data-coluna": "criterio" }, det(it, b, "criterion_id", true)),
      h("td", { "data-coluna": "obrigacao" }, det(it, b, "obligation_id", true)),
      h("td", { "data-coluna": "linha" }, det(it, b, "line")),
      h("td", { "data-coluna": "mensagem", class: "text-break sdqe-col-texto" }, det(it, b, "message")),
      h("td", {}, botaoPainel("Detalhe", b, (btn) => abrirItem(ctx.doc, b, it, btn))),
    );
  };
  let corpoAlertas: Filho;
  if (!alertas.length) {
    corpoAlertas = semLinhas(T.semAlertas, null, typeof ind.counts?.alerts === "number" ? ["counts.alerts = ", campo("span", `${base}/counts/alerts`, ind.counts.alerts)] : null);
  } else {
    corpoAlertas = [
      ctx.v11 ? null : h("div", { class: "alert alert-secondary small py-2", role: "note", "data-aviso": "alertas-10" }, T.alertas10),
      barraFiltros(ctx, "sq", [
        selectFiltro(ctx, "sq", "severidade", "Severidade", SEVERIDADES.map((s) => [s, s] as const)),
        ctx.v11 ? selectFiltro(ctx, "sq", "codigo", "Código", distintos(alertas, "code")) : null,
        ctx.v11 ? selectFiltro(ctx, "sq", "canal", "Canal", distintos(alertas, "source")) : null,
      ].filter((x): x is HTMLElement => x !== null)),
      filtrados.length
        ? tabela("tabela-alertas", "Alertas da spec", ["ID", "Severidade", "Código", "Canal", "Requisito", "Critério", "Obrigação", "Linha", "Mensagem", "Detalhe"], f.ordem, filtrados.map(linhaAlerta))
        : semLinhas(T.nenhumFiltro, "#/qualidade"),
    ];
  }

  const crit = (ind.reasons ?? []).findIndex((r) => r.code === "critical");
  const critHtml =
    crit >= 0
      ? [
          campo("span", `${base}/reasons/${crit}/message`, ind.reasons![crit]!.message),
          ": ",
          (ind.reasons![crit]!.items ?? []).map((x, j) => [campo("span", `${base}/reasons/${crit}/items/${j}`, x, "badge text-bg-danger sdqe-mono"), " "]),
        ]
      : h("span", { class: "text-body-secondary" }, "nenhum motivo critical no documento");

  const bloqFiltrados = ordenar(bloqueados.filter(({ it }) => passaBusca(it, f.busca)), f.ordem, []);
  const blocoBloq: Filho = ctx.v11
    ? bloqueados.length
      ? bloqFiltrados.length
        ? tabela(
            "tabela-bloqueados",
            "Critérios bloqueados",
            ["Critério", "Evidência"],
            null,
            bloqFiltrados.map(({ i, it }) =>
              h(
                "tr",
                { "data-item": it.id },
                h("td", { class: "sdqe-mono" }, campo("span", `${base}/items/${i}/id`, it.id)),
                h("td", {}, botaoPainel("Detalhe", `${base}/items/${i}`, (btn) => abrirItem(ctx.doc, `${base}/items/${i}`, it, btn))),
              ),
            ),
          )
        : semLinhas(T.nenhumFiltro, "#/qualidade")
      : h("p", { class: "text-body-secondary mb-0" }, T.semBloqueados)
    : h("p", { class: "mb-0", "data-aviso": "bloqueados-10" }, T.bloqueados10);
  const blocked = ind.counts?.blocked;

  return h(
    "section",
    { class: "mb-5", id: "secao-specification_quality", "data-secao": nome, "aria-labelledby": "titulo-sq" },
    cabecalhoSecao(nome, ind),
    h(
      "div",
      { class: "row g-3 mb-3" },
      h("div", { class: "col-lg-4" }, resumo(ctx, nome, ind, "critérios prontos")),
      h(
        "div",
        { class: "col-lg-8" },
        contagens(ctx, nome, ind, CONTAGENS_QUALIDADE),
        h(
          "div",
          { class: "row g-2" },
          h("div", { class: "col-md-6" }, card("Alertas Critical", h("div", { class: "small", "data-bloco": "alertas-critical" }, critHtml))),
          h("div", { class: "col-md-6" }, card("Ambiguidades e inconsistências", h("div", { class: "small", "data-bloco": "ambiguidades" }, h("span", { class: "sdqe-valor-na fw-semibold" }, "N/A"), " · ", T.categoria))),
        ),
      ),
    ),
    motivos(ctx, nome, ind),
    mostrarAlertas ? card("Alertas da spec", corpoAlertas, { "data-bloco": "alertas" }) : null,
    mostrarBloq
      ? card(
          "Critérios bloqueados",
          [h("div", { class: "fs-4 fw-semibold mb-2" }, typeof blocked === "number" ? campo("span", `${base}/counts/blocked`, blocked) : "N/A"), blocoBloq],
          { "data-bloco": "bloqueados" },
        )
      : null,
  );
}

// ------------------------------------------------------------------ Specification Compliance

function secaoConformidade(ctx: Contexto): HTMLElement {
  const nome = "specification_compliance" as const;
  const base = `/indicators/${nome}`;
  const ind = ctx.doc.indicators[nome];
  const { f } = ctx;
  const itens: Linha[] = (ind.items ?? []).map((it, i) => ({ i, it }));
  const estados = lista(f, "estado").filter((e) => (ESTADOS_CONFORMIDADE as readonly string[]).includes(e));
  const filtrados = ordenar(
    itens.filter(({ it }) => (!estados.length || estados.includes(it.state)) && passaBusca(it, f.busca)),
    f.ordem,
    ESTADOS_CONFORMIDADE,
  );
  const linha = ({ i, it }: Linha) => {
    const b = `${base}/items/${i}`;
    const v = CONFORMIDADE[it.state] ?? { texto: it.state, icone: "bi-dash-circle", enfase: "" };
    const inf = new Set(it.inferred_fields ?? []);
    const cel = (k: "evidence_level" | "origin" | "probable_origin" | "confirmed_origin") =>
      h("td", { "data-coluna": k }, valor(`${b}/${k}`, it[k] ?? null, inf.has(k) ? "sdqe-inferido" : ""));
    const d = it.detail;
    let testes: Filho;
    if (!d) testes = det(it, b, "tests");
    else if ((d.unavailable_fields ?? []).includes("tests")) testes = fixo(T.indisponivel);
    else if (!Array.isArray(d.tests) || !d.tests.length) testes = fixo(T.vazia);
    else
      testes = (d.tests as Record<string, unknown>[]).map((t, j) =>
        h("div", { class: "text-break", "data-teste": String(t.test_id ?? "") }, valor(`${b}/detail/tests/${j}/name`, t.name, "sdqe-mono"), " · ", valor(`${b}/detail/tests/${j}/outcome`, t.outcome)),
      );
    return h(
      "tr",
      { "data-item": it.id, "data-linha-de": b },
      h("td", { class: "sdqe-mono text-nowrap" }, campo("span", `${b}/id`, it.id)),
      h("td", { "data-coluna": "requisito" }, det(it, b, "requirement_id", true)),
      h(
        "td",
        { "data-coluna": "texto", class: "text-break sdqe-col-texto" },
        det(it, b, "text"),
        d?.exception === true ? h("div", { class: "small text-warning-emphasis mt-1", "data-excecao": "" }, icone("bi-person-exclamation"), ` ${T.excecao}`) : null,
      ),
      h("td", { "data-coluna": "testes", class: "small sdqe-col-id" }, testes),
      h("td", {}, h("span", { class: `sdqe-selo text-nowrap ${v.enfase}`, "data-estado-de": `${b}/state`, "data-estado": it.state }, icone(v.icone), v.texto)),
      cel("evidence_level"),
      cel("origin"),
      cel("probable_origin"),
      cel("confirmed_origin"),
      h("td", { "data-coluna": "motivos", class: "small sdqe-col-id" }, codigos(ctx.doc, b, it.reasons)),
      h("td", {}, botaoPainel("Detalhe", b, (btn) => abrirItem(ctx.doc, b, it, btn))),
    );
  };
  const tab: Filho = !itens.length
    ? semLinhas(T.semItens, null, motivoDisponibilidade(nome, ind))
    : [
        barraFiltros(ctx, "sc", [selectFiltro(ctx, "sc", "estado", "Estado", ESTADOS_CONFORMIDADE.map((e) => [e, CONFORMIDADE[e]!.texto] as const))]),
        filtrados.length
          ? tabela(
              "tabela-criterios",
              "Critérios e estado de conformidade",
              ["Critério", "Requisito", "Texto", "Testes", "Estado", "Nível de evidência", "Origem", "Origem provável", "Origem confirmada", "Motivos", "Detalhe"],
              f.ordem,
              filtrados.map(linha),
            )
          : semLinhas(T.nenhumFiltro, "#/qualidade"),
      ];
  const hist = ind.critical_history ?? [];
  const histHtml = hist.length
    ? h(
        "ul",
        { class: "list-unstyled small mb-0", "data-historico-critical": "" },
        hist.map((c, i) => {
          const b = `${base}/critical_history/${i}`;
          return h(
            "li",
            { class: "mb-1" },
            campo("span", `${b}/run_id`, c.run_id, "sdqe-mono"),
            " · ",
            valor(`${b}/finished_at`, c.finished_at, "sdqe-mono"),
            " · ",
            c.items.map((x, j) => [campo("span", `${b}/items/${j}`, x, "badge bg-body-tertiary text-body border sdqe-mono"), " "]),
            c.resolved ? h("strong", {}, "resolvido") : h("span", { class: "text-danger-emphasis" }, "não resolvido"),
          );
        }),
      )
    : h("p", { class: "small text-body-secondary mb-0" }, "O documento não traz histórico de Critical para este indicador.");
  return h(
    "section",
    { class: "mb-5", id: "secao-specification_compliance", "data-secao": nome, "aria-labelledby": "titulo-sc" },
    cabecalhoSecao(nome, ind),
    h(
      "div",
      { class: "row g-3 mb-3" },
      h("div", { class: "col-lg-4" }, resumo(ctx, nome, ind, "critérios")),
      h(
        "div",
        { class: "col-lg-8" },
        contagens(ctx, nome, ind, [...PARTES_GRAFICO.specification_compliance!.map(([k, r]) => [k, r, false] as const), ["total", "Total", false]]),
        grafico(nome, ind, PARTES_GRAFICO.specification_compliance!, "Critérios por estado de conformidade", "grafico-qualidade-sc"),
      ),
    ),
    h("div", { class: "row g-3" }, h("div", { class: "col-lg-6" }, motivos(ctx, nome, ind)), h("div", { class: "col-lg-6" }, card("Histórico de Critical", histHtml))),
    card("Critérios", tab, { "data-bloco": "criterios" }),
  );
}

// ------------------------------------------------------------------ Code Mutation

function porOperador(ctx: Contexto, ind: Indicador): HTMLElement {
  const base = "/indicators/code_mutation_score/breakdown/by_operator";
  let corpo: Filho;
  const bd = ind.breakdown?.by_operator;
  if (!ctx.v11) corpo = h("p", { class: "small text-body-secondary mb-0" }, fixo(T.semDetalhe, ""));
  else if (!bd || !Object.keys(bd).length) corpo = h("p", { class: "small text-body-secondary mb-0" }, "O documento não traz estados por operador.");
  else
    corpo = h(
      "div",
      { class: "table-responsive" },
      h(
        "table",
        { class: "table table-sm mb-0", id: "tabela-operadores" },
        h("caption", { class: "visually-hidden" }, "Estados por operador"),
        h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Operador"), MUTACAO.map(([, r]) => h("th", { scope: "col", class: "text-end" }, r)), h("th", { scope: "col", class: "text-end" }, "Total"))),
        h(
          "tbody",
          {},
          Object.entries(bd).map(([op, c]) =>
            h(
              "tr",
              { "data-operador": op },
              h("th", { scope: "row", class: "sdqe-mono fw-normal" }, op),
              [...MUTACAO.map(([k]) => k), "total"].map((k) => h("td", { class: "text-end" }, typeof (c as Record<string, unknown>)[k] === "number" ? campo("span", ponteiro("indicators", "code_mutation_score", "breakdown", "by_operator", op, k), (c as Record<string, number>)[k]!) : "")),
            ),
          ),
        ),
      ),
    );
  void base;
  return card("Estados por operador", corpo, { "data-bloco": "operadores" });
}

function secaoMutacao(ctx: Contexto): HTMLElement {
  const nome = "code_mutation_score" as const;
  const base = `/indicators/${nome}`;
  const ind = ctx.doc.indicators[nome];
  const { f } = ctx;
  const itens: Linha[] = (ind.items ?? []).map((it, i) => ({ i, it }));
  const estados = lista(f, "estado").filter((e) => (ESTADOS_MUTANTE as readonly string[]).includes(e));
  const filtrados = ordenar(
    itens.filter(
      ({ it }) => (!estados.length || estados.includes(it.state)) && (!lista(f, "operador").length || lista(f, "operador").includes(textoDetalhe(it.detail, "operator"))) && passaBusca(it, f.busca),
    ),
    f.ordem,
    ESTADOS_MUTANTE,
  );
  const linha = ({ i, it }: Linha) => {
    const b = `${base}/items/${i}`;
    const sobre = it.state === "Survived";
    return h(
      "tr",
      { "data-item": it.id, "data-linha-de": b },
      h("td", { class: "sdqe-mono small text-break sdqe-col-id" }, campo("span", `${b}/id`, it.id)),
      h("td", { "data-coluna": "operador" }, det(it, b, "operator", true)),
      h(
        "td",
        { "data-coluna": "local", class: "small text-break" },
        it.detail ? [det(it, b, "file", true), " ", h("span", { class: "d-block" }, "linha ", det(it, b, "line"), " · coluna ", det(it, b, "column"))] : det(it, b, "file"),
      ),
      h("td", { "data-coluna": "original" }, h("code", { class: "text-break" }, det(it, b, "original"))),
      h("td", { "data-coluna": "mutado" }, h("code", { class: "text-break" }, det(it, b, "replacement"))),
      h("td", { "data-coluna": "testes", class: "small" }, det(it, b, "killing_tests", true)),
      h(
        "td",
        {},
        h("span", { class: `sdqe-selo text-nowrap${sobre ? " text-warning-emphasis" : ""}`, "data-estado-de": `${b}/state`, "data-estado": it.state }, icone(sobre ? "bi-search" : "bi-check2"), campo("span", `${b}/state`, it.state)),
        sobre ? h("div", { class: "small text-warning-emphasis", "data-lacuna": "" }, LACUNA) : null,
      ),
      h("td", {}, botaoPainel("Detalhe", b, (btn) => abrirItem(ctx.doc, b, it, btn))),
    );
  };
  const tab: Filho = !itens.length
    ? semLinhas(T.semItens, null, motivoDisponibilidade(nome, ind))
    : [
        ctx.v11 ? null : h("div", { class: "alert alert-secondary small py-2", role: "note", "data-aviso": "operador-10" }, T.operador10),
        barraFiltros(ctx, "cm", [
          selectFiltro(ctx, "cm", "estado", "Estado", ESTADOS_MUTANTE.map((e) => [e, e] as const)),
          ...(ctx.v11 ? [selectFiltro(ctx, "cm", "operador", "Operador", distintos(itens, "operator"))] : []),
        ]),
        filtrados.length
          ? tabela("tabela-mutantes", "Mutantes de código", ["Mutante", "Operador", "Local", "Original", "Mutado", "Testes que detectaram", "Estado", "Detalhe"], f.ordem, filtrados.map(linha))
          : semLinhas(T.nenhumFiltro, "#/qualidade"),
      ];
  return h(
    "section",
    { class: "mb-5", id: "secao-code_mutation_score", "data-secao": nome, "aria-labelledby": "titulo-cm" },
    cabecalhoSecao(nome, ind),
    h(
      "div",
      { class: "row g-3 mb-3" },
      h("div", { class: "col-lg-4" }, resumo(ctx, nome, ind, "mutantes pontuáveis mortos")),
      h(
        "div",
        { class: "col-lg-8" },
        contagens(ctx, nome, ind, [...MUTACAO.map(([k, r]) => [k, r, false] as const), ["total", "Total", false]]),
        grafico(nome, ind, PARTES_GRAFICO.code_mutation_score!, "Mutantes por estado", "grafico-qualidade-cm"),
      ),
    ),
    porOperador(ctx, ind),
    motivos(ctx, nome, ind),
    card("Mutantes", tab, { "data-bloco": "mutantes" }),
  );
}

// ------------------------------------------------------------------ página

const MONTAR: Record<Secao, (ctx: Contexto) => HTMLElement> = {
  specification_quality: secaoQualidade,
  specification_compliance: secaoConformidade,
  code_mutation_score: secaoMutacao,
};

export function secoesVisiveis(f: Filtros): Secao[] {
  return lista(f, "indicador").length ? SECOES.filter((s) => lista(f, "indicador").includes(s)) : [...SECOES];
}

/** Abre o painel do item pedido no hash (item=<id>), na primeira seção visível que o contém. */
export function abrirItemDoHash(doc: IndicatorsDocument, f: Filtros): boolean {
  if (!f.item) return false;
  for (const s of secoesVisiveis(f)) {
    const i = (doc.indicators[s].items ?? []).findIndex((it) => it.id === f.item);
    if (i < 0) continue;
    const b = `/indicators/${s}/items/${i}`;
    const botao = Array.from(document.querySelectorAll<HTMLElement>("[data-painel-de]")).find((e) => e.dataset.painelDe === b) ?? null;
    abrirItem(doc, b, doc.indicators[s].items![i]!, botao);
    return true;
  }
  return false;
}

export function qualidade(doc: IndicatorsDocument, quebras: readonly Quebra[], reconhecidos: readonly Par[], ignoradosRota: readonly Par[]): HTMLElement[] {
  const { f, ignorados } = lerFiltros(doc, reconhecidos);
  const todosIgnorados = [...ignoradosRota, ...ignorados];
  const ctx: Contexto = { rota: "qualidade", doc, f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
  const visiveis = secoesVisiveis(f);
  return [
    cabecalho(doc, "Quality Report"),
    h(
      "div",
      { class: "app-content" },
      h(
        "div",
        { class: "container-fluid", id: "relatorio-qualidade", "data-schema": doc.schema_version },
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
          "nav",
          { class: "nav nav-pills mb-4 gap-1", "aria-label": "Seções do relatório" },
          h("a", { class: `nav-link${lista(f, "indicador").length ? "" : " active"}`, href: "#/qualidade", "aria-current": lista(f, "indicador").length ? null : "page" }, "Todas"),
          SECOES.map((s) => {
            const ativo = lista(f, "indicador").length === 1 && lista(f, "indicador")[0] === s;
            return h("a", { class: `nav-link${ativo ? " active" : ""}`, href: hrefRota("qualidade", { indicador: [s] }), "aria-current": ativo ? "page" : null }, TITULO[s]);
          }),
        ),
        visiveis.map((s) => MONTAR[s](ctx)),
      ),
    ),
  ];
}
