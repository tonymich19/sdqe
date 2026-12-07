// Quality Gate Report (M4.6, #/quality-gate): explica a decisão que o núcleo gravou no manifest
// (indicators.quality_gate.gate) sem criar um segundo mecanismo de decisão. O painel não recalcula
// status, não soma motivos e não decide se um motivo bloqueia: copia campos e mostra textos fixos
// tirados de docs/guia.md e dos modelos do núcleo (QualityGate, RiskGate; D-46-01). Blocos visuais em ./relatorio.
import { h, icone, type Filho } from "../dom";
import { quebrasPorIndicador, type Quebra } from "../evidencias";
import { GATE } from "../formatar";
import type { IndicatorsDocument } from "../gerado/contrato";
import { hrefRota, type NomeRota, type Par } from "../rotas";
import { campo } from "./comum";
import { cabecalho, faixaOrigem } from "./overview";
import {
  barraFiltros,
  botaoEvidencia,
  card,
  codigos,
  fixo,
  lerFiltros,
  lista,
  resumo,
  selectFiltro,
  seloConformidade,
  semLinhas,
  T,
  tabela,
  valor,
  type Contexto,
} from "./relatorio";

const NOME = "quality_gate" as const;
const BASE = `/indicators/${NOME}`;
const CTX_GATE = `${BASE}/gate_context`;

export const TG = {
  semMotivos: "O núcleo não gravou motivo para este gate.",
  excecaoNaoComprova: "Exceção humana autorizada não é cobertura nem comprovação de qualidade.",
  excecaoSemDetalhe: "Quem autorizou, quando, a justificativa e a validade da exceção não estão no documento de indicadores; ficam no analysis.json da execução.",
  semContexto10: "O documento não traz o contexto do gate (contrato 1.0).",
  riscoNaoAvaliado: "Gate por risco não avaliado nesta execução (só com sdqe ciclo --gate-risco e o bloco risk no sdqe.json).",
  semNivel: "sem nível declarado",
  indisponivel: "indisponível",
  semGate10: "não disponível no contrato 1.0",
  naoGravado: "não gravado",
  fotografia: "O documento é uma fotografia: a tendência do gate entre execuções não é calculada pelo painel.",
  nestaExecucao: "nesta execução",
  resolvido: "Resolvido",
  naoResolvido: "Não resolvido",
} as const;

/** Textos fixos do bloco "Como o núcleo decide" (D-46-01): regra do núcleo, não aplicada aos dados. */
export const REGRAS = {
  status: [
    ["aprovado", "Nenhum motivo gravado: aprovação integral. Código de saída 0."],
    ["aprovado_com_excecoes", "Código de saída 0, só no perfil padrão: o único motivo é exceção humana autorizada. A aprovação não é integral e nunca equivale a aprovado."],
    ["reprovado", "Execução completa com ao menos um motivo de qualidade (Critical, teste falhando, critério sem teste, classificação sem aprovação, resultado manual inválido e outros). Código de saída 1."],
    ["incompleto", "Alguma etapa falhou, ficou parcial ou bloqueada (motivo etapa_incompleta); os motivos de qualidade continuam listados. Código de saída 2."],
  ],
  perfil: [
    ["padrao", "Perfil padrão: exceção humana sozinha não reprova, mas a aprovação deixa de ser integral."],
    ["oficial", "Perfil oficial (--exigir-oficial): exceção humana reprova, e critério coberto só por testes não oficiais também é motivo de qualidade."],
  ],
} as const;

type Reg = Record<string, unknown>;
const strs = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);

/** Relatório de cada indicador, para os links de "Críticos sem resolução". */
const ROTA_INDICADOR: Record<string, NomeRota> = {
  specification_quality: "qualidade",
  specification_compliance: "qualidade",
  code_mutation_score: "qualidade",
  requirement_coverage: "rastreabilidade",
  test_pass_rate: "execucao",
  specification_mutation_score: "mutacao-spec",
};

function cabecalhoGate(): HTMLElement {
  return h(
    "div",
    { class: "d-flex flex-wrap align-items-baseline gap-2 mb-3 border-bottom pb-2" },
    h("h2", { class: "fs-4 mb-0 me-auto", id: "titulo-qg" }, campo("span", `${BASE}/label`, "Quality Gate")),
    h(
      "span",
      { class: "small d-flex flex-wrap gap-2" },
      h("a", { href: hrefRota("qualidade") }, "Quality Report"),
      h("a", { href: hrefRota("rastreabilidade") }, "Traceability Matrix"),
      h("a", { href: "#/overview" }, icone("bi-arrow-left"), " Voltar ao Overview"),
    ),
  );
}

function decisao(ctx: Contexto): HTMLElement {
  const ind = ctx.doc.indicators[NOME];
  const g = ind.gate;
  if (!g) return card("Decisão do núcleo", h("p", { class: "small text-body-secondary mb-0" }, fixo("O documento não traz a decisão do gate.")), { "data-bloco": "decisao" });
  const v = GATE[g.status];
  return card(
    "Decisão do núcleo",
    [
      h(
        "div",
        { class: `d-flex align-items-center gap-2 ${v.enfase}`, "data-estado-de": `${BASE}/gate/status`, "data-estado": g.status },
        icone(v.icone, "fs-3"),
        h("span", { class: "sdqe-gate-status", "data-campo": `${BASE}/gate/status`, "data-texto": v.texto }, v.texto),
      ),
      h(
        "dl",
        { class: "row small mb-0 mt-2" },
        h("dt", { class: "col-sm-5" }, "Perfil"),
        h("dd", { class: "col-sm-7" }, campo("span", `${BASE}/gate/profile`, g.profile, "sdqe-mono")),
        h("dt", { class: "col-sm-5" }, "Código de saída"),
        h("dd", { class: "col-sm-7" }, campo("span", `${BASE}/gate/code`, g.code, "sdqe-mono")),
        h("dt", { class: "col-sm-5" }, "Execução"),
        h("dd", { class: "col-sm-7" }, ind.source ? campo("span", `${BASE}/source/run_id`, ind.source.run_id, "sdqe-mono text-break") : fixo(T.indisponivel)),
      ),
    ],
    { "data-bloco": "decisao" },
  );
}

function regras(ctx: Contexto): HTMLElement {
  const g = ctx.doc.indicators[NOME].gate;
  const marca = (atual: boolean) => (atual ? h("span", { class: "badge text-bg-primary ms-1", "data-nesta-execucao": "" }, TG.nestaExecucao) : null);
  const lista = (titulo: string, xs: readonly (readonly [string, string])[], atual: string | undefined, attr: string) =>
    h(
      "div",
      { class: "col-lg-6" },
      h("h4", { class: "fs-6" }, titulo),
      h(
        "dl",
        { class: "small mb-0" },
        xs.map(([k, texto]) => [
          h("dt", { class: "sdqe-mono", [attr]: k }, k, marca(k === atual)),
          h("dd", { class: "mb-2", "data-fixo": "" }, texto),
        ]),
      ),
    );
  return card(
    "Como o núcleo decide",
    [
      h("p", { class: "small text-body-secondary", "data-fixo": "" }, "Regra do núcleo (docs/guia.md, evaluate_gate). O painel não aplica a regra; só marca o status e o perfil gravados."),
      h("div", { class: "row g-3" }, lista("Status", REGRAS.status, g?.status, "data-regra-status"), lista("Perfis", REGRAS.perfil, g?.profile, "data-regra-perfil")),
    ],
    { "data-bloco": "regras" },
  );
}

function linkItem(ctx: Contexto, ptr: string, id: string): Filho {
  const el = campo("span", ptr, id, "badge bg-body-tertiary text-body border sdqe-mono text-wrap text-break text-start");
  const temId = (nome: "requirement_coverage" | "test_pass_rate") => (ctx.doc.indicators[nome].items ?? []).some((x) => x.id === id);
  if (temId("requirement_coverage")) return h("a", { href: hrefRota("rastreabilidade", { item: [id] }), "data-link-item": "rastreabilidade" }, el);
  if (temId("test_pass_rate")) return h("a", { href: hrefRota("execucao", { item: [id] }), "data-link-item": "execucao" }, el);
  return el;
}

function motivosGate(ctx: Contexto): HTMLElement {
  const ind = ctx.doc.indicators[NOME];
  const g = ind.gate!;
  const rsInd = ind.reasons ?? [];
  const cods = lista(ctx.f, "motivo");
  const b = ctx.f.busca?.toLowerCase();
  const codigosDoc: [string, string][] = [];
  for (const r of g.reasons) if (!codigosDoc.some(([c]) => c === r.code)) codigosDoc.push([r.code, r.code]);
  let corpo: Filho;
  if (!g.reasons.length) corpo = h("p", { class: "small text-body-secondary mb-0", "data-sem-motivos": "" }, fixo(TG.semMotivos));
  else {
    const linhas = g.reasons
      .map((r, i) => ({ r, i, ri: rsInd[i]?.code === r.code ? rsInd[i]! : null }))
      .filter(({ r, ri }) => (!cods.length || cods.includes(r.code)) && (!b || [r.code, r.artifact ?? "", ri?.message ?? "", ...r.items].join("\n").toLowerCase().includes(b)))
      .map(({ r, i, ri }) => {
        const p = `${BASE}/gate/reasons/${i}`;
        return h(
          "tr",
          { "data-motivo": r.code },
          h("td", { "data-coluna": "motivo", class: "sdqe-mono fw-semibold" }, campo("span", `${p}/code`, r.code)),
          h("td", { "data-coluna": "artefato", class: "sdqe-mono small" }, valor(`${p}/artifact`, r.artifact)),
          h("td", { "data-coluna": "mensagem", class: "small" }, ri ? campo("span", `${BASE}/reasons/${i}/message`, ri.message) : valor(`${BASE}/reasons/${i}/message`, null)),
          h("td", { "data-coluna": "itens", class: "small" }, r.items.length ? h("div", { class: "d-flex flex-wrap gap-1" }, r.items.map((x, j) => linkItem(ctx, `${p}/items/${j}`, x))) : fixo(T.vazia)),
          h("td", { "data-coluna": "evidencia" }, ri ? botaoEvidencia(ctx, r.code, `${BASE}/reasons/${i}/evidence`, ri.evidence) : null),
        );
      });
    corpo = linhas.length ? tabela("tabela-motivos-gate", "Motivos do gate", ["Motivo", "Artefato", "Mensagem", "Itens", "Evidência"], null, linhas) : semLinhas(T.nenhumFiltro, hrefRota("quality-gate"));
  }
  return card("Motivos do gate", [barraFiltrosGate(ctx, codigosDoc), corpo], { "data-bloco": "motivos-gate" });
}

function barraFiltrosGate(ctx: Contexto, codigosDoc: [string, string][]): HTMLElement {
  const barra = barraFiltros(ctx, "qg", [selectFiltro(ctx, "qg", "motivo", "Motivo", codigosDoc)]);
  // o gate não tem ordem própria: a tabela segue a ordem gravada pelo núcleo
  barra.querySelector('[data-filtro="ordem"]')?.closest("div")?.remove();
  return barra;
}

/** Campo do gate_context nos três casos: contrato 1.0, indisponível na fonte e valor. */
function campoContexto(ctx: Contexto, chave: string): { tipo: "sem"; el: HTMLElement } | { tipo: "valor"; v: unknown } {
  const gc = ctx.doc.indicators[NOME].gate_context as Reg | null | undefined;
  if (!gc) return { tipo: "sem", el: h("p", { class: "small text-body-secondary mb-0", "data-sem-contexto": "" }, fixo(TG.semContexto10)) };
  if (strs(gc.unavailable_fields).includes(chave)) return { tipo: "sem", el: h("p", { class: "small mb-0", "data-indisponivel": chave }, fixo(TG.indisponivel)) };
  return { tipo: "valor", v: gc[chave] };
}

function excecoes(ctx: Contexto): HTMLElement {
  const c = campoContexto(ctx, "exceptions");
  let corpo: Filho;
  if (c.tipo === "sem") corpo = c.el;
  else {
    const xs = strs(c.v);
    const naMatriz = new Set((ctx.doc.indicators.requirement_coverage.items ?? []).map((x) => x.id));
    corpo = [
      h("div", { class: "alert alert-info small py-2", role: "note", "data-aviso": "excecao" }, icone("bi-info-circle"), " ", TG.excecaoNaoComprova),
      !Array.isArray(c.v)
        ? valor(`${CTX_GATE}/exceptions`, null)
        : xs.length
          ? h(
              "ul",
              { class: "list-unstyled mb-2" },
              xs.map((id, j) => {
                const el = campo("span", `${CTX_GATE}/exceptions/${j}`, id);
                return h("li", { class: "mb-1 d-flex flex-wrap gap-2 align-items-center", "data-excecao": id }, naMatriz.has(id) ? h("a", { href: hrefRota("rastreabilidade", { item: [id] }), class: "sdqe-mono" }, el) : h("span", { class: "sdqe-mono" }, el), seloConformidade(ctx.doc, id));
              }),
            )
          : h("p", { class: "small mb-2" }, fixo(T.vazia)),
      h("p", { class: "small text-body-secondary mb-0", "data-fixo": "" }, TG.excecaoSemDetalhe),
    ];
  }
  return card("Exceções humanas", corpo, { "data-bloco": "excecoes" });
}

function listaCodigos(ptr: string, v: unknown): Filho {
  if (!Array.isArray(v)) return valor(ptr, null);
  const xs = strs(v);
  if (!xs.length) return fixo(T.vazia);
  return xs.map((x, j) => h("div", { class: "sdqe-mono text-break" }, campo("span", `${ptr}/${j}`, x)));
}

function risco(ctx: Contexto): HTMLElement {
  const c = campoContexto(ctx, "risk_gate");
  let corpo: Filho;
  if (c.tipo === "sem") corpo = c.el;
  else if (c.v === null || c.v === undefined) corpo = h("p", { class: "small mb-0", "data-risco": "nao-avaliado" }, fixo(TG.riscoNaoAvaliado));
  else {
    const rg = c.v as Reg;
    const p = `${CTX_GATE}/risk_gate`;
    const reqs = Array.isArray(rg.requirements) ? (rg.requirements as Reg[]) : [];
    corpo = [
      h("p", { class: "small mb-1" }, "Níveis declarados: ", h("span", { class: "d-inline-flex flex-wrap gap-1" }, listaCodigos(`${p}/levels`, rg.levels))),
      typeof rg.note === "string" ? h("p", { class: "small text-body-secondary", "data-nota-risco": "" }, campo("span", `${p}/note`, rg.note)) : null,
      reqs.length
        ? tabela(
            "tabela-risco",
            "Gate por risco",
            ["Requisito", "Nível", "Exige", "Atende", "Falta", "Validação manual"],
            null,
            reqs.map((r, i) => {
              const b = `${p}/requirements/${i}`;
              return h(
                "tr",
                { "data-requisito": String(r.requirement_id) },
                h("td", { class: "sdqe-mono" }, campo("span", `${b}/requirement_id`, String(r.requirement_id))),
                h("td", { "data-coluna": "nivel", class: "small" }, r.level === null || r.level === undefined ? fixo(TG.semNivel) : campo("span", `${b}/level`, String(r.level), "sdqe-mono")),
                h("td", { "data-coluna": "exige", class: "small" }, listaCodigos(`${b}/required`, r.required)),
                h("td", { "data-coluna": "atende", class: "small" }, listaCodigos(`${b}/met`, r.met)),
                h("td", { "data-coluna": "falta", class: "small" }, listaCodigos(`${b}/missing`, r.missing)),
                h("td", { "data-coluna": "validacao", class: "small sdqe-mono" }, valor(`${b}/manual_validation`, r.manual_validation ?? null)),
              );
            }),
          )
        : h("p", { class: "small mb-0" }, fixo(T.vazia)),
    ];
  }
  return card("Gate por risco", corpo, { "data-bloco": "risco" });
}

function criticos(ctx: Contexto): HTMLElement {
  const us = ctx.doc.snapshot.quality.unresolved_critical;
  const corpo = us.length
    ? tabela(
        "tabela-criticos",
        "Críticos sem resolução",
        ["Indicador", "Execução", "Itens"],
        null,
        us.map((u, i) => {
          const b = `/snapshot/quality/unresolved_critical/${i}`;
          const rota = ROTA_INDICADOR[u.indicator];
          const nome = campo("span", `${b}/indicator`, u.indicator);
          return h(
            "tr",
            { "data-indicador": u.indicator },
            h("td", { class: "sdqe-mono small" }, rota ? h("a", { href: hrefRota(rota) }, nome) : nome),
            h("td", { class: "sdqe-mono small" }, campo("span", `${b}/run_id`, u.run_id)),
            h("td", { class: "small" }, h("div", { class: "d-flex flex-wrap gap-1" }, u.items.map((x, j) => campo("span", `${b}/items/${j}`, x, "badge bg-body-tertiary text-body border sdqe-mono text-wrap text-break text-start")))),
          );
        }),
      )
    : h("p", { class: "small mb-0" }, fixo(T.vazia));
  return card("Críticos sem resolução", corpo, { "data-bloco": "criticos" });
}

function completude(ctx: Contexto): HTMLElement {
  const c = ctx.doc.snapshot.completeness;
  const nf = ctx.doc.snapshot.newer_failed_attempts;
  const p = "/snapshot/completeness";
  const linha = (rot: string, chave: "missing" | "incomplete" | "invalid") =>
    [h("dt", { class: "col-sm-5" }, rot), h("dd", { class: "col-sm-7" }, c[chave].length ? c[chave].map((x, j) => h("div", { class: "sdqe-mono" }, campo("span", `${p}/${chave}/${j}`, x))) : fixo(T.vazia))];
  return card(
    "Completude da execução",
    [
      h("p", { class: "fw-semibold mb-2", "data-estado-de": `${p}/complete`, "data-estado": String(c.complete) }, c.complete ? "completa" : "incompleta"),
      h("dl", { class: "row small mb-2" }, linha("Ausentes", "missing"), linha("Incompletos", "incomplete"), linha("Inválidos", "invalid")),
      h("h4", { class: "fs-6" }, "Tentativas mais novas que falharam"),
      nf.length
        ? h(
            "ul",
            { class: "list-unstyled small mb-0", "data-tentativas": "" },
            nf.map((a, i) => h("li", {}, campo("span", `/snapshot/newer_failed_attempts/${i}/indicator`, a.indicator, "sdqe-mono"), " · ", campo("span", `/snapshot/newer_failed_attempts/${i}/run_id`, a.run_id, "sdqe-mono"))),
          )
        : h("p", { class: "small mb-0" }, fixo(T.vazia)),
    ],
    { "data-bloco": "completude" },
  );
}

function historico(ctx: Contexto): HTMLElement {
  const runs = ctx.doc.runs;
  const tabRuns = runs.length
    ? tabela(
        "tabela-execucoes-gate",
        "Execuções do documento",
        ["Execução", "Comando", "Fim", "Status da execução", "Gate"],
        null,
        runs.map((r, i) => {
          const b = `/runs/${i}`;
          const gs = (r as { quality_gate_status?: string | null }).quality_gate_status;
          return h(
            "tr",
            { "data-run": r.run_id },
            h("td", { class: "sdqe-mono small" }, campo("span", `${b}/run_id`, r.run_id)),
            h("td", { class: "sdqe-mono small" }, campo("span", `${b}/command`, r.command)),
            h("td", { class: "sdqe-mono small" }, valor(`${b}/finished_at`, r.finished_at ?? null)),
            h("td", { class: "sdqe-mono small" }, campo("span", `${b}/status`, r.status)),
            h("td", { class: "small", "data-coluna": "gate" }, !ctx.v11 ? fixo(TG.semGate10) : gs === null || gs === undefined ? fixo(TG.naoGravado) : campo("span", `${b}/quality_gate_status`, gs, "sdqe-mono")),
          );
        }),
      )
    : h("p", { class: "small mb-0" }, fixo(T.vazia));
  const hs = ctx.doc.indicators[NOME].critical_history ?? [];
  const tabHist = hs.length
    ? tabela(
        "tabela-historico-gate",
        "Histórico de motivos críticos",
        ["Execução", "Fim", "Itens", "Situação", "Resolução"],
        null,
        hs.map((x, i) => {
          const b = `${BASE}/critical_history/${i}`;
          return h(
            "tr",
            { "data-run": x.run_id },
            h("td", { class: "sdqe-mono small" }, campo("span", `${b}/run_id`, x.run_id)),
            h("td", { class: "sdqe-mono small" }, valor(`${b}/finished_at`, x.finished_at ?? null)),
            h("td", { class: "small" }, x.items.map((t, j) => h("div", { class: "sdqe-mono text-break" }, campo("span", `${b}/items/${j}`, t)))),
            h(
              "td",
              {},
              h("span", { class: `sdqe-selo text-nowrap ${x.resolved ? "text-success-emphasis" : "text-danger-emphasis"}`, "data-estado-de": `${b}/resolved`, "data-estado": String(x.resolved) }, icone(x.resolved ? "bi-check-circle" : "bi-exclamation-circle"), x.resolved ? TG.resolvido : TG.naoResolvido),
            ),
            h("td", { class: "small" }, x.resolution ? [valor(`${b}/resolution/kind`, x.resolution.kind, "sdqe-mono"), " · ", valor(`${b}/resolution/run_id`, x.resolution.run_id, "sdqe-mono")] : h("span", { class: "text-body-secondary" }, T.naoAplica)),
          );
        }),
      )
    : h("p", { class: "small mb-0" }, fixo(T.vazia));
  return card("Histórico do gate", [h("h4", { class: "fs-6" }, "Execuções do documento"), tabRuns, h("h4", { class: "fs-6 mt-3" }, "Histórico de motivos críticos"), tabHist], { "data-bloco": "historico-gate" });
}

function limitacoes(ctx: Contexto): HTMLElement {
  const lim = ctx.doc.indicators[NOME].limitations ?? [];
  return card(
    "Limitações",
    [lim.length ? codigos(ctx.doc, BASE, lim, "limitations") : h("p", { class: "small mb-2" }, fixo(T.vazia)), h("p", { class: "small text-body-secondary mb-0", "data-fixo": "" }, TG.fotografia)],
    { "data-bloco": "limitacoes" },
  );
}

function alertas(): HTMLElement {
  return card(
    "Alertas relevantes",
    h(
      "ul",
      { class: "list-unstyled small mb-0" },
      h("li", { class: "mb-1" }, h("a", { href: hrefRota("qualidade", { severidade: ["Critical"] }), "data-link": "alertas-critical" }, icone("bi-exclamation-octagon"), " Alertas Critical no Quality Report")),
      h("li", {}, h("a", { href: hrefRota("rastreabilidade", { estado: ["sem_teste"] }), "data-link": "sem-teste" }, icone("bi-diagram-3"), " Critérios sem teste na Traceability Matrix")),
    ),
    { "data-bloco": "alertas" },
  );
}

export function qualityGate(doc: IndicatorsDocument, quebras: readonly Quebra[], reconhecidos: readonly Par[], ignoradosRota: readonly Par[]): HTMLElement[] {
  const ind = doc.indicators[NOME];
  const comGate = !!ind.gate;
  const lidos = comGate ? lerFiltros(doc, reconhecidos) : { f: { listas: {}, busca: null, ordem: null, item: null }, ignorados: [...reconhecidos] };
  const todosIgnorados = [...ignoradosRota, ...lidos.ignorados];
  const ctx: Contexto = { rota: "quality-gate", doc, f: lidos.f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
  return [
    cabecalho(doc, "Quality Gate Report"),
    h(
      "div",
      { class: "app-content" },
      h(
        "div",
        { class: "container-fluid", id: "relatorio-quality-gate", "data-schema": doc.schema_version },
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
          { class: "mb-4", "data-secao": NOME, "aria-labelledby": "titulo-qg" },
          cabecalhoGate(),
          h("div", { class: "row g-3 mb-3" }, h("div", { class: "col-lg-4" }, resumo(ctx, NOME, ind, "")), h("div", { class: "col-lg-8" }, decisao(ctx), regras(ctx))),
          comGate ? motivosGate(ctx) : null,
          h("div", { class: "row g-3" }, h("div", { class: "col-lg-5" }, excecoes(ctx)), h("div", { class: "col-lg-7" }, risco(ctx))),
          h("div", { class: "row g-3" }, h("div", { class: "col-lg-7" }, criticos(ctx)), h("div", { class: "col-lg-5" }, completude(ctx))),
          historico(ctx),
          h("div", { class: "row g-3" }, h("div", { class: "col-lg-6" }, limitacoes(ctx)), h("div", { class: "col-lg-6" }, alertas())),
        ),
      ),
    ),
  ];
}
