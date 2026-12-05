// Overview (M3): monta a tela aprovada no M2 a partir de qualquer documento indicators.v1 válido.
// Todo número exibido é campo do documento e leva o JSON Pointer em data-campo.
import { h, icone, type Filho } from "../dom";
import { quebrasPorIndicador, type Quebra } from "../evidencias";
import { atualidade, classificacao, DISPONIBILIDADE, GATE, origem, percentual, SEM_MOTIVO } from "../formatar";
import type { IndicatorsDocument, Metric1 } from "../gerado/contrato";
import { hrefRota } from "../rotas";
import {
  ATALHOS,
  CARDS,
  hrefAtalho,
  motivoPreferido,
  numeroAtalho,
  partesPresentes,
  semMedida,
  type DefAtalho,
  type DefCard,
  type Indicador,
} from "../selecionar";
import { campo, itensMono, marcador, motivoNa, selo } from "./comum";

const ITENS_GATE_VISIVEIS = 10;

/** Quebras de referência agrupadas por indicador (só leitura; nada é recalculado). */
type Afetados = ReadonlyMap<string, readonly Quebra[]>;
const NENHUM: Afetados = new Map();

/** Aviso no card: classificação preservada, integridade da evidência não confirmada. */
function avisoIntegridade(nome: string, qs: readonly Quebra[] | undefined): HTMLElement | null {
  if (!qs?.length) return null;
  return h(
    "div",
    { class: "alert alert-warning small py-2 px-2 mb-2", role: "note", "data-integridade": "nao-confirmada", "data-integridade-de": nome },
    h("strong", {}, icone("bi-exclamation-triangle-fill"), " Integridade da evidência não confirmada."),
    " Há referência de evidência ligada a este indicador que não existe no documento (lista em Situação dos dados). ",
    "A classificação mostrada é a recebida do núcleo, sem alteração, mas não deve ser tratada como plenamente confiável.",
  );
}

/** Aviso no Quality Gate quando o documento tem referências quebradas; a decisão não é recalculada. */
function avisoGate(quebras: readonly Quebra[], afetados: Afetados): HTMLElement | null {
  if (!quebras.length) return null;
  const doGate = afetados.get("quality_gate")?.length ?? 0;
  return h(
    "div",
    { class: "alert alert-warning small py-2 px-2 mt-2 mb-0", role: "note", "data-aviso-gate": "integridade" },
    h("strong", {}, icone("bi-exclamation-triangle-fill"), " O documento tem referências de evidência quebradas"),
    doGate ? ", inclusive ligadas ao próprio Quality Gate. " : ". ",
    "A decisão acima é a registrada pelo núcleo e não foi recalculada pelo painel; a integridade das evidências que a sustentam não pôde ser confirmada. Detalhes em Situação dos dados.",
  );
}

export function cabecalho(doc: IndicatorsDocument, titulo: string): HTMLElement {
  const asOf =
    doc.as_of === null ? h("span", { class: "sdqe-sem-data" }, "data não informada no documento") : campo("span", "/as_of", doc.as_of, "sdqe-mono");
  return h(
    "div",
    { class: "app-content-header" },
    h(
      "div",
      { class: "container-fluid" },
      h(
        "div",
        { class: "row" },
        h(
          "div",
          { class: "col-sm-7" },
          h("h1", { class: "mb-0 fs-3", id: "titulo-pagina", tabindex: "-1" }, titulo),
          h(
            "p",
            { class: "text-body-secondary mb-0 small" },
            "Dados até ",
            asOf,
            " · gerado por ",
            campo("span", "/generator/name", doc.generator.name ?? "sdqe"),
            " ",
            campo("span", "/generator/version", doc.generator.version),
            " · contrato ",
            campo("span", "/indicators_version", doc.indicators_version ?? "", "sdqe-mono"),
          ),
        ),
        h(
          "div",
          { class: "col-sm-5" },
          h(
            "nav",
            { "aria-label": "breadcrumb" },
            h(
              "ol",
              { class: "breadcrumb float-sm-end" },
              h("li", { class: "breadcrumb-item" }, h("a", { href: "#/overview" }, "SDQE")),
              h("li", { class: "breadcrumb-item active", "aria-current": "page" }, titulo),
            ),
          ),
        ),
      ),
    ),
  );
}

export function faixaOrigem(doc: IndicatorsDocument): HTMLElement | null {
  if (doc.project.data_origin !== "simulado") return null;
  return h(
    "div",
    { class: "sdqe-faixa-simulado d-flex gap-3 align-items-start p-3 mb-3", role: "note", id: "faixa-simulado" },
    icone("bi-cone-striped", "fs-3"),
    h(
      "div",
      {},
      h("strong", {}, "Dados simulados."),
      " O documento declara ",
      h("span", { class: "sdqe-mono" }, "project.data_origin"),
      " = ",
      campo("span", "/project/data_origin", doc.project.data_origin, "sdqe-mono"),
      ". Os números não vêm de um projeto real.",
    ),
  );
}

// ------------------------------------------------------------------ Quality Gate

export function destaqueGate(doc: IndicatorsDocument, quebras: readonly Quebra[] = [], afetados: Afetados = NENHUM): HTMLElement {
  const ind = doc.indicators.quality_gate;
  const gate = ind.gate;
  const base = "/indicators/quality_gate";
  const botao = (classe: string) =>
    h("a", { href: hrefRota("quality-gate"), class: `btn ${classe} btn-sm text-nowrap` }, "Abrir o gate ", icone("bi-arrow-right"));
  if (!gate) {
    return h(
      "section",
      { class: "callout callout-secondary sdqe-gate mb-4", "aria-labelledby": "gate-titulo", "data-estado-de": `${base}/gate`, "data-estado": "null", id: "gate" },
      icone("bi-shield", "sdqe-gate-icone text-body-secondary"),
      h(
        "div",
        { class: "flex-grow-1" },
        h("h2", { id: "gate-titulo", class: "fs-6 text-uppercase text-body-secondary mb-1" }, "Quality Gate"),
        h("div", { class: "sdqe-gate-status sdqe-valor-na" }, campo("span", `${base}/metric/display`, ind.metric.display)),
        h("p", { class: "small mb-0" }, "Motivo: ", ...motivoNa(`${base}/availability_reason`, ind.availability_reason)),
        avisoGate(quebras, afetados),
      ),
      botao("btn-outline-secondary"),
    );
  }
  const v = GATE[gate.status];
  const motivos: Filho[] = gate.reasons.length
    ? gate.reasons.map((r, i) => {
        const b = `${base}/gate/reasons/${i}`;
        const selos = r.items.map((it, j) =>
          campo("span", `${b}/items/${j}`, it, "badge bg-body-tertiary text-body border sdqe-mono text-wrap text-start"),
        );
        const visiveis = selos.slice(0, ITENS_GATE_VISIVEIS);
        const resto = selos.slice(ITENS_GATE_VISIVEIS);
        return h(
          "li",
          { class: "mb-1" },
          campo("span", `${b}/code`, r.code, "sdqe-mono fw-semibold"),
          r.artifact !== null ? [" em ", campo("span", `${b}/artifact`, r.artifact, "sdqe-mono")] : null,
          r.items.length ? ": " : null,
          visiveis.flatMap((v) => [v, " "]),
          resto.length ? h("details", { class: "d-inline" }, h("summary", { class: "d-inline" }, "Ver todos os itens"), resto.flatMap((v) => [" ", v])) : null,
        );
      })
    : [h("li", {}, "nenhum motivo")];
  return h(
    "section",
    {
      class: `callout ${v.callout} sdqe-gate mb-4${gate.status === "incompleto" ? " sdqe-gate-incompleto" : ""}`,
      "aria-labelledby": "gate-titulo",
      "data-estado-de": `${base}/gate/status`,
      "data-estado": gate.status,
      id: "gate",
    },
    icone(v.icone, `sdqe-gate-icone ${v.enfase}`),
    h(
      "div",
      { class: "flex-grow-1" },
      h("h2", { id: "gate-titulo", class: "fs-6 text-uppercase text-body-secondary mb-1" }, "Quality Gate"),
      h("div", { class: `sdqe-gate-status ${v.enfase}`, "data-campo": `${base}/gate/status`, "data-texto": v.texto }, v.texto),
      h(
        "div",
        { class: "small text-body-secondary mb-2" },
        "perfil ",
        campo("span", `${base}/gate/profile`, gate.profile, "sdqe-mono"),
        " · código de saída ",
        campo("span", `${base}/gate/code`, gate.code, "sdqe-mono"),
        ind.source ? [" · execução ", campo("span", `${base}/source/run_id`, ind.source.run_id, "sdqe-mono")] : null,
      ),
      h("h3", { class: "fs-6 mb-1" }, "Motivos"),
      h("ul", { class: "list-unstyled mb-0 small" }, motivos),
      avisoGate(quebras, afetados),
    ),
    botao(v.botao),
  );
}

// ------------------------------------------------------------------ atalhos

function atalho(doc: IndicatorsDocument, a: DefAtalho, afetados: Afetados): HTMLElement {
  const ind = doc.indicators[a.indicador];
  const base = `/indicators/${a.indicador}`;
  const c = classificacao(ind.classification);
  const n = numeroAtalho(ind, a.chave);
  const fundoClaro = c.fundo === "text-bg-warning";
  const linhas: Filho[] = [h("p", { class: "mb-1 fw-semibold" }, a.titulo)];
  if (n === null) {
    linhas.push(h("h3", {}, semMedida(ind) ? campo("span", `${base}/metric/display`, ind.metric.display) : "N/A"));
    linhas.push(
      h(
        "p",
        { class: "mb-1 sdqe-na-motivo" },
        icone("bi-info-circle"),
        " ",
        ind.availability_reason
          ? campo("span", `${base}/availability_reason/message`, ind.availability_reason.message)
          : h("span", { class: "sdqe-sem-motivo" }, SEM_MOTIVO),
      ),
    );
  } else {
    linhas.push(
      h(
        "h3",
        {},
        campo("span", `${base}/counts/${a.chave}`, n),
        " ",
        h("small", { class: "fs-6 fw-normal" }, a.unidadeIcone ? [icone(a.unidadeIcone), " "] : null, a.unidade),
      ),
    );
    const apoio: Filho[] = [];
    a.apoio.forEach((ap, i) => {
      const v = ind.counts?.[ap.chave];
      if (i) apoio.push(" · ");
      apoio.push(
        h(
          "span",
          { class: "sdqe-apoio", "data-apoio": ap.chave },
          ap.icone ? [icone(ap.icone), " "] : null,
          `${ap.rotulo}: `,
          typeof v === "number" ? campo("strong", `${base}/counts/${ap.chave}`, v) : h("strong", {}, "N/A"),
        ),
      );
    });
    if (a.nota) {
      if (apoio.length) apoio.push(" · ");
      apoio.push(h("span", { class: "sdqe-nota" }, a.notaIcone ? [icone(a.notaIcone), " "] : null, a.nota));
    }
    if (apoio.length) linhas.push(h("p", { class: "mb-1" }, apoio));
  }
  const rodapeLinha: Filho[] = [selo(c.texto, c.icone)];
  if (ind.freshness === "desatualizado") {
    rodapeLinha.push(" · ", h("span", { class: "sdqe-selo", "data-estado-de": `${base}/freshness`, "data-estado": "desatualizado" }, icone("bi-clock-history"), "Desatualizado"));
  }
  if (afetados.get(a.indicador)?.length) {
    rodapeLinha.push(" · ", h("span", { class: "fw-semibold", "data-integridade": "nao-confirmada" }, icone("bi-exclamation-triangle-fill"), " Evidência não confirmada"));
  }
  if (a.mostrarMotivo && n !== null) {
    const m = motivoPreferido(ind, a.preferidos);
    if (m) {
      const b = `${base}/reasons/${m.indice}`;
      rodapeLinha.push(" · ", campo("span", `${b}/message`, m.motivo.message));
      if (a.mostrarItens && m.motivo.items?.length) rodapeLinha.push(": ", ...itensMono(`${b}/items`, m.motivo.items, 5));
    }
  }
  linhas.push(h("p", { class: "mb-0 small" }, rodapeLinha));
  return h(
    "div",
    { class: "col-xl-4 col-md-6" },
    h(
      "div",
      {
        class: `small-box ${c.fundo}`,
        "data-atalho": a.indicador,
        "data-estado-de": `${base}/classification`,
        "data-estado": String(ind.classification),
      },
      h("div", { class: "inner" }, linhas),
      icone(a.iconeFundo, "small-box-icon"),
      h(
        "a",
        { href: hrefAtalho(a), class: `small-box-footer ${fundoClaro ? "link-dark" : "link-light"} link-underline-opacity-0 link-underline-opacity-50-hover` },
        a.rodape.texto,
        " ",
        icone("bi-arrow-right-circle"),
      ),
    ),
  );
}

export function atalhos(doc: IndicatorsDocument, afetados: Afetados = NENHUM): HTMLElement[] {
  return [h("h2", { class: "fs-5 mb-3" }, "Pontos de atenção"), h("div", { class: "row", id: "atalhos" }, ATALHOS.map((a) => atalho(doc, a, afetados)))];
}

// ------------------------------------------------------------------ cards

function linhaMetrica(base: string, m: Metric1, card: DefCard): Filho[] {
  if (m.numerator === null || m.denominator === null) return [];
  return [
    card.mostrarRotuloMetrica ? [campo("span", `${base}/label`, m.label), ": "] : null,
    campo("span", `${base}/numerator`, m.numerator),
    ` ${card.meio} `,
    campo("span", `${base}/denominator`, m.denominator),
    ` ${card.sufixo}`,
  ];
}

function secundarias(base: string, ind: Indicador): Filho[] {
  return (ind.secondary_metrics ?? []).map((m, i) => {
    const b = `${base}/secondary_metrics/${i}`;
    return h(
      "span",
      { class: "sdqe-secundaria", "data-secundaria": m.name },
      " · ",
      campo("span", `${b}/label`, m.label),
      ": ",
      campo("strong", `${b}/display`, m.display, m.value === null ? "sdqe-valor-na" : undefined),
      m.value === null ? [" (", h("span", { class: "sdqe-sem-motivo" }, SEM_MOTIVO), ")"] : null,
    );
  });
}

const ANOTACAO: Record<string, (b: string) => { antes?: Filho; depois?: Filho }> = {
  sobreviventes: () => ({ depois: " (possível lacuna nos testes — requer investigação)" }),
  nao_conforme_confirmado: () => ({
    antes: [icone("bi-x-octagon-fill", "text-danger-emphasis"), " "],
    depois: [" ", h("span", { class: "badge text-bg-success-subtle text-success-emphasis border border-success-subtle" }, icone("bi-person-check"), " Revisada")],
  }),
  falha_em_investigacao: () => ({ antes: [icone("bi-search"), " "] }),
  evidencia_experimental: () => ({ depois: [" ", h("span", { class: "badge bg-body-tertiary text-body border" }, icone("bi-flask"), " Experimental")] }),
};

function grafico(base: string, ind: Indicador, card: DefCard): HTMLElement | null {
  const g = card.grafico;
  if (!g) return null;
  const partes = partesPresentes(ind, g);
  if (!partes.length) return null;
  return h(
    "div",
    { class: "mb-2" },
    h(
      "div",
      { class: `position-relative sdqe-grafico${g.tipo === "rosca" ? " sdqe-grafico-rosca" : ""}` },
      h("canvas", { id: g.id, role: "img", "aria-label": g.descricao, "data-grafico": ind.id }),
    ),
    h(
      "ul",
      { class: "visually-hidden", "data-legenda": g.id },
      partes.map((p) => h("li", {}, `${p.rotulo}: `, campo("span", `${base}/counts/${p.chave}`, p.valor))),
    ),
  );
}

function cardIndicador(doc: IndicatorsDocument, card: DefCard, afetados: Afetados): HTMLElement {
  const ind = doc.indicators[card.indicador];
  const base = `/indicators/${card.indicador}`;
  const c = classificacao(ind.classification);
  const d = DISPONIBILIDADE[ind.availability];
  const semClass = ["invalido", "ausente", "nao_aplicavel"].includes(ind.availability);
  const na = semMedida(ind);
  const corpo: Filho[] = [];
  corpo.push(avisoIntegridade(card.indicador, afetados.get(card.indicador)));
  if (card.subtitulo) corpo.push(h("div", { class: "text-body-secondary small" }, card.subtitulo));
  corpo.push(semClass ? selo(d.texto, d.icone, "text-body-secondary") : selo(c.texto, c.icone, c.enfase));
  const valor = campo("span", `${base}/metric/display`, ind.metric.display, ind.metric.inferred ? "sdqe-inferido" : undefined);
  corpo.push(h("div", { class: `sdqe-valor mt-2${na ? " sdqe-valor-na" : ""}` }, valor));
  if (ind.metric.bounds) {
    corpo.push(
      h(
        "div",
        { class: "small text-body-secondary", "data-bounds": "" },
        "entre ",
        h("span", { "data-campo-formatado": `${base}/metric/bounds/low` }, percentual(ind.metric.bounds.low)),
        " e ",
        h("span", { "data-campo-formatado": `${base}/metric/bounds/high` }, percentual(ind.metric.bounds.high)),
      ),
    );
  }
  const apoio: Filho[] = na
    ? ["Motivo: ", ...motivoNa(`${base}/availability_reason`, ind.availability_reason)]
    : [...linhaMetrica(`${base}/metric`, ind.metric, card)];
  const sec = secundarias(base, ind);
  if (apoio.length || sec.length) corpo.push(h("div", { class: "text-body-secondary small mb-2" }, apoio, sec));
  const f = atualidade(ind.freshness);
  const o = origem(ind.data_origin ?? null);
  corpo.push(
    h(
      "div",
      { class: "sdqe-marcadores mb-2" },
      marcador(d.texto, d.icone, "", `${base}/availability`, ind.availability),
      marcador(f.texto, f.icone, f.enfase, `${base}/freshness`, String(ind.freshness)),
      ind.data_origin === "simulado" ? null : marcador(o.texto, o.icone, o.enfase, `${base}/data_origin`, String(ind.data_origin ?? null)),
      ind.metric.inferred ? marcador("Inferido", "bi-lightbulb", "border-info text-info-emphasis", `${base}/metric/inferred`, "true") : null,
    ),
  );
  const mis = ind.mismatched_inputs ?? [];
  if (ind.freshness === "desatualizado" && mis.length) {
    corpo.push(
      h(
        "p",
        { class: "small mb-2" },
        mis.length > 1 ? "Entradas que mudaram desde a medição: " : "Entrada que mudou desde a medição: ",
        ...itensMono(`${base}/mismatched_inputs`, mis, 20),
      ),
    );
  }
  corpo.push(grafico(base, ind, card));
  const reasons = ind.reasons ?? [];
  if (reasons.length) {
    corpo.push(
      h(
        "ul",
        { class: "small mb-0 ps-3", "data-motivos": ind.id },
        reasons.map((r, i) => {
          const an = ANOTACAO[r.code]?.(`${base}/reasons/${i}`) ?? {};
          return h("li", { "data-code": r.code }, an.antes ?? null, campo("span", `${base}/reasons/${i}/message`, r.message), an.depois ?? null);
        }),
      ),
    );
  }
  const classes = [
    "card",
    semClass ? "" : `card-outline ${c.card}`,
    "sdqe-indicador",
    "h-100",
    d.classe,
  ].filter(Boolean);
  return h(
    "div",
    {
      class: classes.join(" "),
      "data-indicador": card.indicador,
      "data-estado-de": `${base}/classification`,
      "data-estado": String(ind.classification),
    },
    ind.data_origin === "simulado" ? h("div", { class: "ribbon-wrapper ribbon-lg" }, h("div", { class: "ribbon text-bg-warning" }, "Simulado")) : null,
    h("div", { class: "card-header" }, h("h3", { class: "card-title" }, campo("span", `${base}/label`, ind.label))),
    h("div", { class: "card-body" }, corpo),
    h("div", { class: "card-footer small" }, h("a", { href: hrefRota(card.relatorio.rota, card.relatorio.filtros) }, card.relatorio.texto)),
  );
}

export function cards(doc: IndicatorsDocument, afetados: Afetados = NENHUM): HTMLElement[] {
  const [q, rc, sc, tpr, cm, sm] = CARDS as [DefCard, DefCard, DefCard, DefCard, DefCard, DefCard];
  const col = (classe: string, el: HTMLElement) => h("div", { class: classe }, el);
  const ci = (c: DefCard) => cardIndicador(doc, c, afetados);
  return [
    h("h2", { class: "fs-5 mb-3 mt-2" }, "Indicadores"),
    h(
      "div",
      { class: "row g-3 mb-4", id: "indicadores" },
      col("col-lg-4", ci(q)),
      col("col-lg-4", ci(rc)),
      col("col-lg-4", ci(sc)),
      col("col-lg-4", ci(tpr)),
      h(
        "div",
        { class: "col-lg-8" },
        h(
          "section",
          { class: "sdqe-familia h-100", "aria-labelledby": "familia-mutacao" },
          h("div", { class: "sdqe-familia-titulo", id: "familia-mutacao" }, icone("bi-bug"), " Mutação"),
          h("div", { class: "row g-3" }, col("col-md-6", ci(cm)), col("col-md-6", ci(sm))),
        ),
      ),
    ),
  ];
}

// ------------------------------------------------------------------ situação dos dados

function lista(base: string, itens: readonly string[]): Filho {
  return itens.length ? itensMono(base, itens, 50) : h("span", { class: "text-body-secondary" }, "vazia");
}

const ROTULO_QUALIDADE: [string, string][] = [
  ["critico", "crítico"],
  ["atencao", "atenção"],
  ["adequado", "adequado"],
  ["sem_classificacao", "sem classificação"],
];

export function situacao(doc: IndicatorsDocument, quebras: readonly Quebra[]): HTMLElement {
  const s = doc.snapshot;
  const t = s.temporal;
  const c = s.completeness;
  const contagens: Filho[] = [];
  for (const [k, rot] of ROTULO_QUALIDADE) {
    const v = s.quality.counts[k];
    if (typeof v !== "number") continue;
    if (contagens.length) contagens.push(" · ");
    contagens.push(`${rot} `, campo("span", `/snapshot/quality/counts/${k}`, v));
  }
  const integridade = quebras.length
    ? h(
        "div",
        { class: "callout callout-warning mb-0", id: "integridade", "data-quebras": "sim" },
        h("strong", {}, icone("bi-link-45deg"), " Integridade referencial: referências de evidência quebradas."),
        " O documento cita ids que não existem nele mesmo. Os indicadores não foram alterados; os afetados mostram o aviso no próprio card e o Quality Gate mostra um aviso junto da decisão.",
        h(
          "ul",
          { class: "small mb-0 mt-2" },
          quebras.map((q) =>
            h(
              "li",
              { "data-quebra": q.caminho },
              h("span", { class: "sdqe-mono" }, q.caminho),
              " cita ",
              h("span", { class: "sdqe-mono" }, q.id),
              q.alvo === "evidence" ? ", que não existe em evidence[]" : ", que não existe em artifacts[]",
            ),
          ),
        ),
      )
    : h(
        "div",
        { class: "callout callout-success mb-0", id: "integridade", "data-quebras": "nao" },
        h("strong", {}, icone("bi-link-45deg"), " Integridade referencial:"),
        " todas as referências de evidência do documento existem.",
      );
  const semHash = h(
    "p",
    { class: "small text-body-secondary mt-2 mb-0", id: "sem-verificacao-hash" },
    icone("bi-info-circle"),
    " A integridade referencial só confere que os ids citados existem no próprio documento. O painel não tem acesso aos artefatos e ",
    h("strong", {}, "não verificou criptograficamente"),
    " os hashes (", h("code", {}, "sha256"), ") deles. O que aparece sobre hashes, como a atualidade de cada indicador, é o que o núcleo registrou no documento.",
  );
  return h(
    "div",
    { class: "card mb-4", id: "situacao" },
    h("div", { class: "card-header" }, h("h2", { class: "card-title fs-6" }, "Situação dos dados")),
    h(
      "div",
      { class: "card-body" },
      h(
        "div",
        { class: "row g-3" },
        h(
          "div",
          { class: "col-md-4" },
          h(
            "div",
            { class: `callout ${t.consistent ? "callout-success" : "callout-info"} mb-0`, "data-estado-de": "/snapshot/temporal/consistent", "data-estado": String(t.consistent) },
            h("strong", {}, icone(t.consistent ? "bi-clock" : "bi-clock-history"), " Consistência temporal:"),
            " ",
            campo("span", "/snapshot/temporal/consistent", t.consistent),
            ". Desatualizados: ",
            lista("/snapshot/temporal/stale", t.stale),
          ),
        ),
        h(
          "div",
          { class: "col-md-4" },
          h(
            "div",
            { class: `callout ${c.complete ? "callout-success" : "callout-warning"} mb-0`, "data-estado-de": "/snapshot/completeness/complete", "data-estado": String(c.complete) },
            h("strong", {}, icone(c.complete ? "bi-check2-circle" : "bi-exclamation-circle"), " Completude:"),
            " ",
            campo("span", "/snapshot/completeness/complete", c.complete),
            ". ",
            h("span", { class: "sdqe-mono" }, "missing"),
            ": ",
            lista("/snapshot/completeness/missing", c.missing),
            "; ",
            h("span", { class: "sdqe-mono" }, "incomplete"),
            ": ",
            lista("/snapshot/completeness/incomplete", c.incomplete),
            "; ",
            h("span", { class: "sdqe-mono" }, "invalid"),
            ": ",
            lista("/snapshot/completeness/invalid", c.invalid),
            ".",
          ),
        ),
        h(
          "div",
          { class: "col-md-4" },
          h(
            "div",
            { class: "callout callout-info mb-0" },
            h("strong", {}, icone("bi-list-check"), " Classificações:"),
            " ",
            contagens.length ? contagens : h("span", { class: "text-body-secondary" }, "não informadas no documento"),
          ),
        ),
        h("div", { class: "col-12" }, integridade, semHash),
      ),
      h(
        "p",
        { class: "small text-body-secondary mt-3 mb-0" },
        "Críticos sem resolução e tentativas mais novas que falharam (",
        h("span", { class: "sdqe-mono" }, "snapshot.quality.unresolved_critical"),
        ", ",
        h("span", { class: "sdqe-mono" }, "snapshot.newer_failed_attempts"),
        ") ficam no relatório do Quality Gate (M4).",
      ),
    ),
  );
}

export function overview(doc: IndicatorsDocument, quebras: readonly Quebra[]): HTMLElement[] {
  const afetados = quebrasPorIndicador(doc, quebras);
  return [
    cabecalho(doc, "Overview"),
    h(
      "div",
      { class: "app-content" },
      h(
        "div",
        { class: "container-fluid" },
        faixaOrigem(doc),
        destaqueGate(doc, quebras, afetados),
        atalhos(doc, afetados),
        cards(doc, afetados),
        situacao(doc, quebras),
      ),
    ),
  ];
}

