// Quality Report (M4.1, #/qualidade): Specification Quality, Specification Compliance e Code
// Mutation. Lê o documento indicators 1.0 ou 1.1 e só copia campos: nenhum indicador, percentual,
// contagem ou decisão é calculado aqui. Todo número leva o JSON Pointer em data-campo.
import { h, icone, type Filho } from "../dom";
import { quebrasPorIndicador, type Quebra } from "../evidencias";
import { atualidade, classificacao, DISPONIBILIDADE, origem, SEM_MOTIVO } from "../formatar";
import type { Detail, IndicatorsDocument, Item } from "../gerado/contrato";
import { abrirPainel, botaoPainel } from "../painel-lateral";
import { ESTADOS_CONFORMIDADE, ESTADOS_MUTANTE, hrefRota, SEVERIDADES, type Par } from "../rotas";
import { LACUNA, ponteiro, semMedida, type Indicador } from "../selecionar";
import { campo, marcador, selo } from "./comum";
import { cabecalho, faixaOrigem } from "./overview";

// ------------------------------------------------------------------ textos fixos (spec v2)

export const T = {
  semDetalhe: "Detalhe não disponibilizado no documento (contrato 1.0).",
  indisponivel: "não disponibilizado pela fonte",
  vazia: "lista vazia na fonte",
  semMensagem: "mensagem não disponibilizada no documento",
  naoAplica: "—",
  contagem10: "não disponibilizado no documento (contrato 1.0)",
  alertas10: "O documento não traz a mensagem, o código nem o critério de cada alerta. O detalhe está no artefato de análise indicado na evidência.",
  bloqueados10: "O documento não lista quais critérios estão bloqueados. A lista está no artefato de análise (ponteiro /blocked_criteria).",
  operador10: "O documento não traz o operador de cada mutante; o identificador é mostrado como gravado pelo núcleo.",
  semItens: "O documento não traz itens para este indicador.",
  semAlertas: "O documento não traz alertas da spec.",
  semBloqueados: "O documento não traz critérios bloqueados.",
  nenhumFiltro: "Nenhum item corresponde aos filtros.",
  excecao: "Liberado por exceção humana: não é comprovação de conformidade.",
  hash: "Hash registrado pelo núcleo; o painel não verificou o arquivo.",
  categoria: "categoria do alerta não disponibilizada no documento",
  historico: "Histórico (não usado no estado)",
  usada: "usada no estado",
  reclassificado: "Reclassificado por pessoa",
  semTrecho: "trecho não disponibilizado no documento",
  referenciaQuebrada: "Referência quebrada",
  semArtefato: "Artefato não encontrado no documento",
  integridade: "Integridade da evidência não confirmada.",
} as const;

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

// ------------------------------------------------------------------ filtros

export interface Filtros {
  indicador: string[];
  tipo: string[];
  severidade: string[];
  codigo: string[];
  canal: string[];
  operador: string[];
  estado: string[];
  busca: string | null;
  ordem: string | null;
  item: string | null;
}

const DE_DETALHE = new Set(["codigo", "canal", "operador", "tipo:bloqueado"]);

/** Separa os filtros reconhecidos pela rota; em documento 1.0 os filtros do detalhe viram ignorados. */
export function lerFiltros(doc: IndicatorsDocument, reconhecidos: readonly Par[]): { f: Filtros; ignorados: Par[] } {
  const f: Filtros = { indicador: [], tipo: [], severidade: [], codigo: [], canal: [], operador: [], estado: [], busca: null, ordem: null, item: null };
  const ignorados: Par[] = [];
  const v11 = doc.schema_version === "1.1";
  for (const [k, v] of reconhecidos) {
    if (!v11 && (DE_DETALHE.has(k) || DE_DETALHE.has(`${k}:${v}`))) {
      ignorados.push([k, v]);
      continue;
    }
    if (k === "busca" || k === "ordem" || k === "item") {
      if (f[k] === null) f[k] = v;
      else ignorados.push([k, v]);
    } else (f[k as keyof Filtros] as string[]).push(v);
  }
  return { f, ignorados };
}

function hashCom(f: Filtros, chave: keyof Filtros, valores: string[] | string | null): string {
  const g: Filtros = { ...f, item: null, [chave]: valores };
  const r: Record<string, string[]> = {};
  for (const k of ["indicador", "tipo", "severidade", "codigo", "canal", "operador", "estado", "busca", "ordem"] as const) {
    const v = g[k];
    if (Array.isArray(v)) {
      if (v.length) r[k] = v;
    } else if (v) r[k] = [v];
  }
  return hrefRota("qualidade", r);
}

/** Comparação de ids com os números comparados como números ("101" > "99"). */
export function compararIds(a: string, b: string): number {
  const pa = a.match(/\d+|\D+/g) ?? [];
  const pb = b.match(/\d+|\D+/g) ?? [];
  for (let i = 0; i < Math.min(pa.length, pb.length); i++) {
    const x = pa[i]!;
    const y = pb[i]!;
    if (x === y) continue;
    const nx = /^\d/.test(x);
    const ny = /^\d/.test(y);
    if (nx && ny) {
      const d = Number(x) - Number(y);
      if (d) return d;
      return x.length - y.length;
    }
    return x < y ? -1 : 1;
  }
  return pa.length - pb.length;
}

type Linha = { i: number; it: Item };

function ordenar(linhas: Linha[], ordem: string | null, ordemEstados: readonly string[]): Linha[] {
  if (!ordem) return linhas;
  const sinal = ordem.startsWith("-") ? -1 : 1;
  const pos = (s: string) => {
    const p = ordemEstados.indexOf(s);
    return p < 0 ? ordemEstados.length : p;
  };
  const cmp = ordem.endsWith("estado") ? (a: Linha, b: Linha) => pos(a.it.state) - pos(b.it.state) : (a: Linha, b: Linha) => compararIds(a.it.id, b.it.id);
  return linhas
    .map((l, k) => ({ l, k }))
    .sort((a, b) => sinal * cmp(a.l, b.l) || a.k - b.k)
    .map((x) => x.l);
}

function textoDetalhe(d: Detail | null | undefined, chave: string): string {
  const v = d?.[chave];
  return typeof v === "string" ? v : "";
}

function passaBusca(it: Item, busca: string | null): boolean {
  if (!busca) return true;
  const alvo = [it.id, ...(it.reasons ?? []), textoDetalhe(it.detail, "message"), textoDetalhe(it.detail, "text"), textoDetalhe(it.detail, "code")].join("\n").toLowerCase();
  return alvo.includes(busca.toLowerCase());
}

// ------------------------------------------------------------------ valores do documento

/** Campo do documento; null vira "N/A" (o ponteiro continua no data-campo). */
function valor(ptr: string, v: unknown, classe = ""): HTMLElement {
  if (v === null || v === undefined) return h("span", { "data-campo": ptr, "data-texto": "N/A", class: `sdqe-valor-na${classe ? ` ${classe}` : ""}` }, "N/A");
  if (typeof v === "object") return h("span", { class: `sdqe-mono text-break ${classe}`.trim() }, JSON.stringify(v));
  return campo("span", ptr, v as string | number | boolean, classe || undefined);
}

const fixo = (texto: string, classe = "text-body-secondary fst-italic") => h("span", { class: classe, "data-fixo": "" }, texto);

/** Campo de detail nos três casos do RF-000: indisponível, null e lista vazia nunca se confundem. */
function det(it: Item, base: string, chave: string, mono = false): Filho {
  const d = it.detail;
  if (!d) return fixo(T.semDetalhe, "text-body-secondary small");
  if ((d.unavailable_fields ?? []).includes(chave)) return fixo(T.indisponivel);
  if (!(chave in d)) return h("span", { class: "text-body-secondary", title: "não se aplica a este tipo de item" }, T.naoAplica);
  const v = d[chave];
  const ptr = `${base}/detail/${chave}`;
  if (Array.isArray(v)) {
    if (!v.length) return fixo(T.vazia);
    return v.map((x, j) => h("div", { class: `text-break${mono ? " sdqe-mono" : ""}` }, valor(`${ptr}/${j}`, x)));
  }
  return valor(ptr, v, mono ? "sdqe-mono text-nowrap" : "text-break");
}

/** Códigos de motivo, com a mensagem do glossário do documento quando ela existe. */
function codigos(doc: IndicatorsDocument, base: string, lista: readonly string[] | undefined, chave = "reasons"): Filho {
  if (!lista?.length) return h("span", { class: "text-body-secondary" }, T.naoAplica);
  const glos = doc.glossary?.reasons ?? {};
  return lista.map((c, j) =>
    h(
      "div",
      { class: "mb-1", "data-codigo": c },
      campo("span", `${base}/${chave}/${j}`, c, "badge bg-body-tertiary text-body border sdqe-mono"),
      " ",
      Object.prototype.hasOwnProperty.call(glos, c)
        ? campo("span", ponteiro("glossary", "reasons", c), glos[c]!, "text-body-secondary")
        : fixo(T.semMensagem),
    ),
  );
}

// ------------------------------------------------------------------ evidências e painel

function blocoEvidencia(doc: IndicatorsDocument, id: string): HTMLElement {
  const k = doc.evidence.findIndex((e) => e.id === id);
  if (k < 0) {
    return h("div", { class: "alert alert-warning py-2", "data-evidencia": id, "data-quebra": "" }, h("strong", {}, T.referenciaQuebrada), ": ", h("span", { class: "sdqe-mono" }, id));
  }
  const ev = doc.evidence[k]!;
  const b = `/evidence/${k}`;
  const ka = doc.artifacts.findIndex((a) => a.id === ev.artifact);
  const linhas: Filho[] = [
    h("dt", { class: "col-4" }, "evidência"),
    h("dd", { class: "col-8" }, campo("span", `${b}/id`, ev.id, "sdqe-mono")),
    h("dt", { class: "col-4" }, "artifact"),
    h("dd", { class: "col-8" }, campo("span", `${b}/artifact`, ev.artifact, "sdqe-mono text-break")),
  ];
  if (ka < 0) linhas.push(h("dt", { class: "col-4" }, "artefato"), h("dd", { class: "col-8 text-warning-emphasis", "data-artefato-ausente": "" }, T.semArtefato));
  else {
    const a = doc.artifacts[ka]!;
    const ab = `/artifacts/${ka}`;
    for (const [rot, ch, v] of [
      ["kind", "kind", a.kind],
      ["run_id", "run_id", a.run_id],
      ["path", "path", a.path],
      ["sha256", "sha256", a.sha256],
    ] as const) {
      linhas.push(h("dt", { class: "col-4" }, rot), h("dd", { class: "col-8" }, valor(`${ab}/${ch}`, v, "sdqe-mono text-break")));
    }
  }
  linhas.push(
    h("dt", { class: "col-4" }, "pointer"),
    h("dd", { class: "col-8" }, campo("span", `${b}/pointer`, ev.pointer, "sdqe-mono text-break")),
    h("dt", { class: "col-4" }, "line"),
    h("dd", { class: "col-8" }, valor(`${b}/line`, ev.line ?? null)),
    h("dt", { class: "col-4" }, "excerpt"),
    h(
      "dd",
      { class: "col-8" },
      ev.excerpt === null || ev.excerpt === undefined
        ? fixo(T.semTrecho)
        : h("pre", { class: "sdqe-mono small mb-0 text-wrap text-break sdqe-trecho", "data-campo": `${b}/excerpt` }, ev.excerpt),
    ),
  );
  return h("div", { class: "card mb-2", "data-evidencia": id }, h("div", { class: "card-body py-2" }, h("dl", { class: "row mb-0" }, linhas)));
}

function valorPainel(ptr: string, v: unknown): Filho {
  if (v === null || v === undefined) return valor(ptr, null);
  if (Array.isArray(v)) {
    if (!v.length) return fixo(T.vazia);
    if (v.every((x) => x === null || typeof x !== "object")) return v.map((x, j) => [valor(`${ptr}/${j}`, x, "badge bg-body-tertiary text-body border sdqe-mono text-wrap text-start"), " "]);
    return v.map((x, j) => h("div", { class: "border rounded p-2 mb-1" }, valorPainel(`${ptr}/${j}`, x)));
  }
  if (typeof v === "object") {
    return h(
      "dl",
      { class: "row mb-0" },
      Object.entries(v as Record<string, unknown>).map(([k, x]) => [h("dt", { class: "col-5 sdqe-mono fw-normal" }, k), h("dd", { class: "col-7 mb-1" }, valorPainel(`${ptr}/${k.replace(/~/g, "~0").replace(/\//g, "~1")}`, x))]),
    );
  }
  return valor(ptr, v, "text-break");
}

function entradas(doc: IndicatorsDocument, it: Item, base: string, nome: "failure_reviews" | "traceability", titulo: string): Filho {
  const d = it.detail!;
  if ((d.unavailable_fields ?? []).includes(nome)) return [h("h3", { class: "fs-6 mt-3" }, titulo), h("p", {}, fixo(T.indisponivel))];
  if (!(nome in d)) return null;
  const lista = d[nome] as Record<string, unknown>[];
  if (!lista.length) return [h("h3", { class: "fs-6 mt-3" }, titulo), h("p", {}, fixo(T.vazia))];
  const cartao = (x: Record<string, unknown>, j: number) => {
    const eb = `${base}/detail/${nome}/${j}`;
    return h(
      "div",
      { class: "card mb-2", "data-entrada": nome, "data-usada": String(x.used_for_state === true) },
      h(
        "div",
        { class: "card-body py-2" },
        h(
          "dl",
          { class: "row mb-1" },
          Object.entries(x)
            .filter(([k]) => k !== "evidence" && k !== "used_for_state")
            .map(([k, v]) => [h("dt", { class: "col-5 sdqe-mono fw-normal" }, k), h("dd", { class: "col-7 mb-1" }, valorPainel(`${eb}/${k}`, v))]),
        ),
        ((x.evidence as string[] | undefined) ?? []).map((id) => blocoEvidencia(doc, id)),
      ),
    );
  };
  const usadas = lista.map((x, j) => [x, j] as const).filter(([x]) => x.used_for_state === true);
  const hist = lista.map((x, j) => [x, j] as const).filter(([x]) => x.used_for_state !== true);
  return [
    h("h3", { class: "fs-6 mt-3" }, titulo),
    usadas.length ? h("div", { "data-bloco": "usadas" }, h("p", { class: "mb-1" }, icone("bi-check2-square"), ` ${T.usada}`), usadas.map(([x, j]) => cartao(x, j))) : null,
    hist.length ? h("div", { "data-bloco": "historico" }, h("p", { class: "mb-1 text-body-secondary" }, icone("bi-clock-history"), ` ${T.historico}`), hist.map(([x, j]) => cartao(x, j))) : null,
  ];
}

/** Conteúdo do painel de um item: campos agrupados pela fonte de cada um. */
export function corpoItem(doc: IndicatorsDocument, base: string, it: Item): Filho[] {
  const d = it.detail;
  const doItem = it.evidence ?? [];
  if (!d) {
    return [
      h("div", { class: "alert alert-secondary py-2", role: "note" }, fixo(T.semDetalhe, "")),
      h("p", { class: "text-body-secondary" }, T.hash),
      h("h3", { class: "fs-6" }, "Evidências do item"),
      doItem.length ? doItem.map((id) => blocoEvidencia(doc, id)) : h("p", {}, fixo(T.vazia)),
    ];
  }
  const dasFontes = new Set<string>();
  const nasFontes = new Set<string>();
  const indisp = d.unavailable_fields ?? [];
  const out: Filho[] = [h("p", { class: "text-body-secondary" }, "Valores copiados do documento, agrupados pela fonte de cada campo. ", T.hash)];
  (d.sources ?? []).forEach((s) => {
    s.evidence.forEach((e) => dasFontes.add(e));
    out.push(
      h(
        "section",
        { class: "mb-3", "data-fonte": s.role },
        h("h3", { class: "fs-6 mt-2" }, "Fonte: ", h("span", { class: "sdqe-mono" }, s.role)),
        h(
          "dl",
          { class: "row mb-2" },
          s.fields.map((f) => {
            nasFontes.add(f);
            const corpo = indisp.includes(f) || !(f in d) ? fixo(T.indisponivel) : valorPainel(`${base}/detail/${f}`, d[f]);
            return [h("dt", { class: "col-4 sdqe-mono fw-normal" }, f), h("dd", { class: "col-8 mb-1", "data-detalhe": f }, corpo)];
          }),
        ),
        s.evidence.map((id) => blocoEvidencia(doc, id)),
      ),
    );
  });
  const soIndisp = indisp.filter((c) => !nasFontes.has(c));
  if (soIndisp.length) {
    out.push(
      h(
        "section",
        { class: "mb-3", "data-indisponiveis": "" },
        h("h3", { class: "fs-6" }, "Não disponibilizado pela fonte"),
        h("dl", { class: "row mb-0" }, soIndisp.map((c) => [h("dt", { class: "col-4 sdqe-mono fw-normal" }, c), h("dd", { class: "col-8 mb-1", "data-detalhe": c }, fixo(T.indisponivel))])),
      ),
    );
  }
  out.push(entradas(doc, it, base, "failure_reviews", "Revisões de falha"), entradas(doc, it, base, "traceability", "Rastreabilidade"));
  const fora = doItem.filter((id) => !dasFontes.has(id));
  if (fora.length) out.push(h("h3", { class: "fs-6 mt-3" }, "Evidências do item"), fora.map((id) => blocoEvidencia(doc, id)));
  return out;
}

function abrirItem(doc: IndicatorsDocument, base: string, it: Item, origemBotao: HTMLElement | null): void {
  abrirPainel(["Detalhe de ", h("span", { class: "sdqe-mono" }, it.id)], corpoItem(doc, base, it), origemBotao);
}

function abrirEvidencias(doc: IndicatorsDocument, titulo: string, ids: readonly string[], origemBotao: HTMLElement): void {
  abrirPainel(["Evidências: ", titulo], [h("p", { class: "text-body-secondary" }, T.hash), ids.map((id) => blocoEvidencia(doc, id))], origemBotao);
}

// ------------------------------------------------------------------ blocos comuns das seções

interface Contexto {
  doc: IndicatorsDocument;
  f: Filtros;
  afetados: ReadonlyMap<string, readonly Quebra[]>;
  v11: boolean;
}

function botaoEvidencia(ctx: Contexto, titulo: string, ptr: string, ids: readonly string[] | undefined): Filho {
  if (!ids?.length) return null;
  return botaoPainel("Evidência", ptr, (b) => abrirEvidencias(ctx.doc, titulo, ids, b));
}

function resumo(ctx: Contexto, nome: Secao, ind: Indicador, sufixo: string): HTMLElement {
  const base = `/indicators/${nome}`;
  const c = classificacao(ind.classification);
  const d = DISPONIBILIDADE[ind.availability];
  const semClass = ["invalido", "ausente", "nao_aplicavel"].includes(ind.availability);
  const na = semMedida(ind);
  const m = ind.metric;
  const f = atualidade(ind.freshness);
  const o = origem(ind.data_origin ?? null);
  const qs = ctx.afetados.get(nome);
  const corpo: Filho[] = [
    qs?.length
      ? h(
          "div",
          { class: "alert alert-warning small py-2 px-2 mb-2", role: "note", "data-integridade": "nao-confirmada", "data-integridade-de": nome },
          h("strong", {}, icone("bi-exclamation-triangle-fill"), ` ${T.integridade}`),
          " Há referência de evidência ligada a este indicador que não existe no documento. A classificação mostrada é a recebida do núcleo, sem alteração.",
        )
      : null,
    semClass ? selo(d.texto, d.icone, "text-body-secondary") : selo(c.texto, c.icone, c.enfase),
    h("div", { class: `sdqe-valor mt-2${na ? " sdqe-valor-na" : ""}` }, campo("span", `${base}/metric/display`, m.display, m.inferred || m.bounds ? "sdqe-inferido" : undefined)),
    m.bounds
      ? h("div", { class: "small", "data-bounds": "" }, icone("bi-lightbulb"), " intervalo ", campo("span", `${base}/metric/bounds/low`, m.bounds.low), "–", campo("span", `${base}/metric/bounds/high`, m.bounds.high))
      : null,
    na
      ? h(
          "p",
          { class: "small mb-2" },
          "Motivo: ",
          ind.availability_reason
            ? [campo("span", `${base}/availability_reason/message`, ind.availability_reason.message), " (", campo("span", `${base}/availability_reason/code`, ind.availability_reason.code, "sdqe-mono"), ")"]
            : h("span", { class: "sdqe-sem-motivo" }, SEM_MOTIVO),
        )
      : m.numerator !== null && m.denominator !== null
        ? h("div", { class: "text-body-secondary small mb-2" }, campo("span", `${base}/metric/label`, m.label), ": ", campo("span", `${base}/metric/numerator`, m.numerator), " de ", campo("span", `${base}/metric/denominator`, m.denominator), ` ${sufixo}`)
        : null,
    (ind.secondary_metrics ?? []).map((s, i) =>
      h(
        "div",
        { class: "small", "data-secundaria": s.name },
        campo("span", `${base}/secondary_metrics/${i}/label`, s.label),
        ": ",
        campo("strong", `${base}/secondary_metrics/${i}/display`, s.display, s.value === null ? "sdqe-valor-na" : undefined),
        s.value === null ? [" (", h("span", { class: "sdqe-sem-motivo" }, SEM_MOTIVO), ")"] : null,
      ),
    ),
    h(
      "div",
      { class: "sdqe-marcadores my-2" },
      marcador(d.texto, d.icone, "", `${base}/availability`, ind.availability),
      marcador(f.texto, f.icone, f.enfase, `${base}/freshness`, String(ind.freshness)),
      marcador(o.texto, o.icone, o.enfase, `${base}/data_origin`, String(ind.data_origin ?? null)),
      m.inferred ? marcador("Inferido", "bi-lightbulb", "border-info text-info-emphasis", `${base}/metric/inferred`, "true") : null,
    ),
    ind.freshness === "desatualizado" && (ind.mismatched_inputs ?? []).length
      ? h(
          "div",
          { class: "small mb-2", "data-divergentes": "" },
          "Entradas divergentes: ",
          (ind.mismatched_inputs ?? []).map((x, i) => [campo("span", `${base}/mismatched_inputs/${i}`, x, "badge bg-body-tertiary text-body border sdqe-mono"), " "]),
        )
      : null,
    ind.latest_attempt
      ? h(
          "div",
          { class: "small mb-2", "data-ultima-tentativa": "" },
          "Última tentativa: ",
          campo("span", `${base}/latest_attempt/run_id`, ind.latest_attempt.run_id, "sdqe-mono"),
          " · ",
          valor(`${base}/latest_attempt/finished_at`, ind.latest_attempt.finished_at, "sdqe-mono"),
          " · ",
          campo("span", `${base}/latest_attempt/run_status`, ind.latest_attempt.run_status, "sdqe-mono"),
          " · ",
          campo("span", `${base}/latest_attempt/artifact_availability`, ind.latest_attempt.artifact_availability, "sdqe-mono"),
        )
      : null,
    botaoEvidencia(ctx, ind.label, `${base}/metric/evidence`, m.evidence),
    ind.source
      ? h("div", { class: "small text-body-secondary mt-2" }, "execução ", campo("span", `${base}/source/run_id`, ind.source.run_id, "sdqe-mono"), " · comando ", campo("span", `${base}/source/command`, ind.source.command, "sdqe-mono"))
      : null,
  ];
  return h(
    "div",
    {
      class: `card ${semClass ? "" : `card-outline ${c.card}`} h-100 ${d.classe}`.replace(/\s+/g, " ").trim(),
      "data-resumo": nome,
      "data-estado-de": `${base}/classification`,
      "data-estado": String(ind.classification),
    },
    h("div", { class: "card-header" }, h("h3", { class: "card-title" }, "Resumo")),
    h("div", { class: "card-body" }, corpo),
  );
}

function contagens(ctx: Contexto, nome: Secao, ind: Indicador, chaves: readonly (readonly [string, string, boolean])[]): HTMLElement {
  const base = `/indicators/${nome}`;
  const c = ind.counts ?? {};
  if (!Object.keys(c).length) return h("p", { class: "small text-body-secondary", "data-sem-contagens": "" }, "O documento não traz contagens para este indicador.");
  const cel: Filho[] = [];
  for (const [k, rot, de11] of chaves) {
    const v = c[k];
    let corpo: Filho;
    if (typeof v === "number") corpo = campo("div", `${base}/counts/${k}`, v, "fs-4 fw-semibold");
    else if (de11 && !ctx.v11) corpo = h("div", { class: "small text-body-secondary", "data-contagem-10": k }, h("span", { "data-fixo": "" }, T.contagem10));
    else continue;
    cel.push(
      h(
        "div",
        { class: "col" },
        h("div", { class: "border rounded p-2 h-100 bg-body", "data-contagem": k }, h("div", { class: "small text-body-secondary" }, rot), corpo, h("div", { class: "small sdqe-mono text-body-secondary text-break" }, `counts.${k}`)),
      ),
    );
  }
  return h("div", { class: "row row-cols-2 row-cols-md-3 row-cols-xxl-4 g-2 mb-3" }, cel);
}

function grafico(nome: Secao, ind: Indicador, partes: readonly (readonly [string, string, string?])[], descricao: string): HTMLElement | null {
  const base = `/indicators/${nome}`;
  const c = ind.counts ?? {};
  const pres = partes.filter(([k]) => typeof c[k] === "number");
  if (!pres.length) return null;
  return h(
    "div",
    { class: "card mb-3" },
    h("div", { class: "card-header" }, h("h3", { class: "card-title" }, descricao)),
    h(
      "div",
      { class: "card-body" },
      h("div", { class: "position-relative sdqe-grafico sdqe-grafico-estados" }, h("canvas", { id: `grafico-qualidade-${CURTO[nome]}`, role: "img", "aria-label": descricao, "data-grafico-qualidade": nome })),
      h(
        "table",
        { class: "visually-hidden", "data-tabela-grafico": nome },
        h("caption", {}, descricao),
        h("tbody", {}, pres.map(([k, r]) => h("tr", {}, h("th", { scope: "row" }, r), h("td", {}, campo("span", `${base}/counts/${k}`, c[k] as number))))),
      ),
    ),
  );
}

/** Partes dos gráficos do relatório (chave em counts, rótulo, cor do tema), na ordem da spec. */
export const PARTES_GRAFICO: Record<"specification_compliance" | "code_mutation_score", readonly (readonly [string, string, string])[]> = {
  specification_compliance: [
    ["conforme", "Conformidade comprovada", "--bs-success"],
    ["indicio_conformidade", "Indício de conformidade", "--bs-info"],
    ["conforme_parcial", "Conformidade parcial", "--bs-teal"],
    ["nao_conforme_confirmado", "Não conformidade confirmada", "--bs-danger"],
    ["falha_em_investigacao", "Falha em investigação", "--bs-warning"],
    ["nao_verificado", "Não verificado", "--bs-gray-400"],
  ],
  code_mutation_score: [
    ["killed", "Killed", "--bs-success"],
    ["survived", "Survived", "--bs-warning"],
    ["invalid", "Invalid", "--bs-secondary"],
    ["equivalent", "Equivalent", "--bs-info"],
    ["indeterminate", "Indeterminado", "--bs-gray-500"],
    ["not_measured", "Não medido", "--bs-gray-400"],
    ["unclassified", "sem_classificacao", "--bs-gray-300"],
  ],
};

function motivos(ctx: Contexto, nome: Secao, ind: Indicador): HTMLElement {
  const base = `/indicators/${nome}`;
  const rs = ind.reasons ?? [];
  const lim = ind.limitations ?? [];
  const corpo: Filho =
    !rs.length && !lim.length
      ? h("p", { class: "small text-body-secondary mb-0" }, "O documento não traz motivos nem limitações para este indicador.")
      : h(
          "ul",
          { class: "list-unstyled small mb-0", "data-motivos": nome },
          rs.map((r, i) =>
            h(
              "li",
              { class: "mb-1", "data-code": r.code },
              campo("span", `${base}/reasons/${i}/code`, r.code, "sdqe-mono fw-semibold"),
              ": ",
              campo("span", `${base}/reasons/${i}/message`, r.message),
              " ",
              (r.items ?? []).map((x, j) => [campo("span", `${base}/reasons/${i}/items/${j}`, x, "badge bg-body-tertiary text-body border sdqe-mono"), " "]),
              botaoEvidencia(ctx, r.code, `${base}/reasons/${i}/evidence`, r.evidence),
            ),
          ),
          lim.length ? h("li", { class: "mt-2", "data-limitacoes": "" }, h("div", { class: "fw-semibold" }, icone("bi-exclamation-diamond"), " Limitações"), codigos(ctx.doc, base, lim, "limitations")) : null,
        );
  return h("div", { class: "card mb-3" }, h("div", { class: "card-header" }, h("h3", { class: "card-title" }, "Motivos e limitações")), h("div", { class: "card-body" }, corpo));
}

function selectFiltro(ctx: Contexto, sec: string, chave: keyof Filtros, rotulo: string, opcoes: readonly (readonly [string, string])[]): HTMLElement {
  const atuais = ctx.f[chave] as string[];
  const id = `filtro-${chave}-${sec}`;
  const sel = h(
    "select",
    { class: "form-select form-select-sm", id, "data-filtro": chave },
    h("option", { value: "" }, "Todos"),
    atuais.length > 1 ? h("option", { value: "*", selected: true, disabled: true }, `vários: ${atuais.join(", ")}`) : null,
    opcoes.map(([v, t]) => h("option", { value: v, selected: atuais.length === 1 && atuais[0] === v }, t)),
  ) as HTMLSelectElement;
  sel.addEventListener("change", () => {
    window.location.hash = hashCom(ctx.f, chave, sel.value ? [sel.value] : []);
  });
  return h("div", { class: "col-sm-6 col-lg" }, h("label", { class: "form-label small mb-1", for: id }, rotulo), sel);
}

function distintos(linhas: readonly Linha[], chave: string): [string, string][] {
  const out: string[] = [];
  for (const { it } of linhas) {
    const v = it.detail?.[chave];
    if (typeof v === "string" && !out.includes(v)) out.push(v);
  }
  return out.map((v) => [v, v]);
}

function barraFiltros(ctx: Contexto, sec: string, selects: HTMLElement[]): HTMLElement {
  const id = `busca-${sec}`;
  const busca = h("input", { class: "form-control", id, type: "search", "data-filtro": "busca", placeholder: "ID, código, mensagem ou texto" }) as HTMLInputElement;
  busca.value = ctx.f.busca ?? "";
  busca.addEventListener("change", () => {
    window.location.hash = hashCom(ctx.f, "busca", busca.value.trim() || null);
  });
  const ordemId = `ordem-${sec}`;
  const ordem = h(
    "select",
    { class: "form-select form-select-sm", id: ordemId, "data-filtro": "ordem" },
    (
      [
        ["", "Ordem do documento"],
        ["id", "ID ↑"],
        ["-id", "ID ↓"],
        ["estado", "Estado ↑"],
        ["-estado", "Estado ↓"],
      ] as const
    ).map(([v, t]) => h("option", { value: v, selected: (ctx.f.ordem ?? "") === v }, t)),
  ) as HTMLSelectElement;
  ordem.addEventListener("change", () => {
    window.location.hash = hashCom(ctx.f, "ordem", ordem.value || null);
  });
  return h(
    "form",
    { class: "row g-2 align-items-end mb-2", role: "search", "aria-label": `Filtros de ${sec}`, "data-barra": sec },
    h(
      "div",
      { class: "col-12 col-lg-4" },
      h("label", { class: "form-label small mb-1", for: id }, "Pesquisar"),
      h("div", { class: "input-group input-group-sm" }, h("span", { class: "input-group-text" }, icone("bi-search")), busca),
    ),
    selects,
    h("div", { class: "col-sm-6 col-lg" }, h("label", { class: "form-label small mb-1", for: ordemId }, "Ordenar"), ordem),
    h("div", { class: "col-sm-6 col-lg-auto" }, h("a", { class: "btn btn-outline-secondary btn-sm w-100", href: "#/qualidade", "data-limpar": "" }, "Limpar filtros")),
  );
}

function semLinhas(texto: string, comBotao: boolean, extra?: Filho): HTMLElement {
  return h(
    "div",
    { class: "text-center text-body-secondary border rounded py-4 small", "data-vazio": "" },
    icone("bi-inbox", "fs-3 d-block mb-1"),
    h("span", { "data-texto-vazio": "" }, texto),
    extra ? h("div", { class: "mt-1" }, extra) : null,
    comBotao ? h("div", { class: "mt-2" }, h("a", { class: "btn btn-outline-secondary btn-sm", href: "#/qualidade", "data-limpar": "" }, "Limpar filtros")) : null,
  );
}

function tabela(id: string, legenda: string, cab: readonly string[], ordem: string | null, linhas: HTMLElement[]): HTMLElement {
  const sort = ordem ? (ordem.startsWith("-") ? "descending" : "ascending") : null;
  const col = ordem ? (ordem.endsWith("estado") ? 1 : 0) : -1;
  return h(
    "div",
    { class: "table-responsive" },
    h(
      "table",
      { class: "table table-sm table-hover align-middle mb-0", id },
      h("caption", { class: "visually-hidden" }, legenda),
      h("thead", {}, h("tr", {}, cab.map((c, i) => h("th", { scope: "col", "aria-sort": i === col ? sort : null }, c)))),
      h("tbody", {}, linhas),
    ),
  );
}

function motivoDisponibilidade(nome: Secao, ind: Indicador): Filho {
  const r = ind.availability_reason;
  if (!r) return null;
  const base = `/indicators/${nome}/availability_reason`;
  return [campo("span", `${base}/message`, r.message), " (", campo("span", `${base}/code`, r.code, "sdqe-mono"), ")"];
}

function cabecalhoSecao(nome: Secao, ind: Indicador): HTMLElement {
  return h(
    "div",
    { class: "d-flex flex-wrap align-items-baseline gap-2 mb-3 border-bottom pb-2" },
    h("h2", { class: "fs-4 mb-0 me-auto", id: `titulo-${CURTO[nome]}` }, campo("span", `/indicators/${nome}/label`, ind.label)),
    h(
      "span",
      { class: "small d-flex flex-wrap gap-2" },
      SECOES.filter((s) => s !== nome).map((s) => h("a", { href: hrefRota("qualidade", { indicador: [s] }) }, TITULO[s])),
      h("a", { href: "#/overview" }, icone("bi-arrow-left"), " Voltar ao Overview"),
    ),
  );
}

const TITULO: Record<Secao, string> = {
  specification_quality: "Specification Quality",
  specification_compliance: "Specification Compliance",
  code_mutation_score: "Code Mutation",
};

const card = (titulo: string, corpo: Filho, attrs: Record<string, string> = {}) =>
  h("div", { class: "card mb-3", ...attrs }, h("div", { class: "card-header" }, h("h3", { class: "card-title" }, titulo)), h("div", { class: "card-body" }, corpo));

// ------------------------------------------------------------------ Specification Quality

function secaoQualidade(ctx: Contexto): HTMLElement {
  const nome = "specification_quality" as const;
  const base = `/indicators/${nome}`;
  const ind = ctx.doc.indicators[nome];
  const itens: Linha[] = (ind.items ?? []).map((it, i) => ({ i, it }));
  const alertas = itens.filter((l) => l.it.kind === "alerta");
  const bloqueados = itens.filter((l) => l.it.kind === "criterio" && l.it.state === "bloqueado");
  const { f } = ctx;
  const mostrarAlertas = !f.tipo.length || f.tipo.includes("alerta");
  const mostrarBloq = !f.tipo.length || f.tipo.includes("bloqueado");

  const filtrados = ordenar(
    alertas.filter(
      ({ it }) =>
        (!f.severidade.length || f.severidade.includes(it.state)) &&
        (!f.codigo.length || f.codigo.includes(textoDetalhe(it.detail, "code"))) &&
        (!f.canal.length || f.canal.includes(textoDetalhe(it.detail, "source"))) &&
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
    corpoAlertas = semLinhas(T.semAlertas, false, typeof ind.counts?.alerts === "number" ? ["counts.alerts = ", campo("span", `${base}/counts/alerts`, ind.counts.alerts)] : null);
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
        : semLinhas(T.nenhumFiltro, true),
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
        : semLinhas(T.nenhumFiltro, true)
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
  const estados = f.estado.filter((e) => (ESTADOS_CONFORMIDADE as readonly string[]).includes(e));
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
    ? semLinhas(T.semItens, false, motivoDisponibilidade(nome, ind))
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
          : semLinhas(T.nenhumFiltro, true),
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
        contagens(ctx, nome, ind, [...PARTES_GRAFICO.specification_compliance.map(([k, r]) => [k, r, false] as const), ["total", "Total", false]]),
        grafico(nome, ind, PARTES_GRAFICO.specification_compliance, "Critérios por estado de conformidade"),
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
  const estados = f.estado.filter((e) => (ESTADOS_MUTANTE as readonly string[]).includes(e));
  const filtrados = ordenar(
    itens.filter(
      ({ it }) => (!estados.length || estados.includes(it.state)) && (!f.operador.length || f.operador.includes(textoDetalhe(it.detail, "operator"))) && passaBusca(it, f.busca),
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
    ? semLinhas(T.semItens, false, motivoDisponibilidade(nome, ind))
    : [
        ctx.v11 ? null : h("div", { class: "alert alert-secondary small py-2", role: "note", "data-aviso": "operador-10" }, T.operador10),
        barraFiltros(ctx, "cm", [
          selectFiltro(ctx, "cm", "estado", "Estado", ESTADOS_MUTANTE.map((e) => [e, e] as const)),
          ...(ctx.v11 ? [selectFiltro(ctx, "cm", "operador", "Operador", distintos(itens, "operator"))] : []),
        ]),
        filtrados.length
          ? tabela("tabela-mutantes", "Mutantes de código", ["Mutante", "Operador", "Local", "Original", "Mutado", "Testes que detectaram", "Estado", "Detalhe"], f.ordem, filtrados.map(linha))
          : semLinhas(T.nenhumFiltro, true),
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
        grafico(nome, ind, PARTES_GRAFICO.code_mutation_score, "Mutantes por estado"),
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
  return f.indicador.length ? SECOES.filter((s) => f.indicador.includes(s)) : [...SECOES];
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
  const ctx: Contexto = { doc, f, afetados: quebrasPorIndicador(doc, quebras), v11: doc.schema_version === "1.1" };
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
          h("a", { class: `nav-link${f.indicador.length ? "" : " active"}`, href: "#/qualidade", "aria-current": f.indicador.length ? null : "page" }, "Todas"),
          SECOES.map((s) => {
            const ativo = f.indicador.length === 1 && f.indicador[0] === s;
            return h("a", { class: `nav-link${ativo ? " active" : ""}`, href: hrefRota("qualidade", { indicador: [s] }), "aria-current": ativo ? "page" : null }, TITULO[s]);
          }),
        ),
        visiveis.map((s) => MONTAR[s](ctx)),
      ),
    ),
  ];
}
