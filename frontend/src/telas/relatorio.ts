// Blocos comuns dos relatórios do M4 (M4.1 em diante): filtros no hash, tabelas, resumo do
// indicador, contagens, gráfico por estado, motivos e o painel lateral do item e das evidências.
// Nada aqui calcula indicador, percentual ou decisão: todo número é campo do documento.
import { h, icone, type Filho } from "../dom";
import type { Quebra } from "../evidencias";
import { atualidade, classificacao, DISPONIBILIDADE, origem, SEM_MOTIVO } from "../formatar";
import type { Detail, IndicatorsDocument, Item } from "../gerado/contrato";
import { abrirPainel, botaoPainel } from "../painel-lateral";
import { hrefRota, type NomeRota, type Par } from "../rotas";
import { ponteiro, semMedida, type Indicador } from "../selecionar";
import { campo, marcador, selo } from "./comum";

export type NomeIndicador = keyof IndicatorsDocument["indicators"];

// ------------------------------------------------------------------ textos fixos (specs do M4)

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

/** Selo dos estados de conformidade (M4.1), reaproveitado pela matriz do M4.2. */
export const CONFORMIDADE: Record<string, { texto: string; icone: string; enfase: string }> = {
  conforme: { texto: "Conformidade comprovada", icone: "bi-check-circle-fill", enfase: "text-success-emphasis" },
  indicio_conformidade: { texto: "Indício de conformidade", icone: "bi-flask", enfase: "text-info-emphasis" },
  conforme_parcial: { texto: "Conformidade parcial", icone: "bi-circle-half", enfase: "text-info-emphasis" },
  nao_conforme_confirmado: { texto: "Não conformidade confirmada", icone: "bi-x-octagon-fill", enfase: "text-danger-emphasis" },
  falha_em_investigacao: { texto: "Falha em investigação", icone: "bi-search", enfase: "text-warning-emphasis" },
  nao_verificado: { texto: "Não verificado", icone: "bi-question-circle", enfase: "text-body-secondary" },
};

/** Item de specification_compliance com o mesmo id (critério), ou null. */
export function itemConformidade(doc: IndicatorsDocument, id: string): { it: Item; i: number } | null {
  const its = doc.indicators.specification_compliance.items ?? [];
  const i = its.findIndex((x) => x.id === id);
  return i < 0 ? null : { it: its[i]!, i };
}

/** Selo do estado de conformidade do critério, com link para o detalhe no Quality Report; sem item, "—". */
export function seloConformidade(doc: IndicatorsDocument, id: string): Filho {
  const c = itemConformidade(doc, id);
  if (!c) return h("span", { class: "text-body-secondary", title: "sem item de mesmo id em specification_compliance" }, T.naoAplica);
  const v = CONFORMIDADE[c.it.state] ?? { texto: c.it.state, icone: "bi-dash-circle", enfase: "" };
  return h(
    "a",
    { href: hrefRota("qualidade", { indicador: ["specification_compliance"], item: [id] }), class: `sdqe-selo text-nowrap ${v.enfase}`, "data-estado-de": `/indicators/specification_compliance/items/${c.i}/state`, "data-estado": c.it.state },
    icone(v.icone),
    v.texto,
  );
}

// ------------------------------------------------------------------ filtros

/** Filtros lidos do hash: listas por chave e as chaves de valor único busca, ordem e item. */
export interface Filtros {
  listas: Record<string, string[]>;
  busca: string | null;
  ordem: string | null;
  item: string | null;
}

export const lista = (f: Filtros, chave: string): string[] => f.listas[chave] ?? [];

/**
 * Separa os filtros reconhecidos pela rota. Em documento 1.0, as chaves (ou chave:valor) de
 * `deDetalhe` dependem de detail e viram ignoradas. busca, ordem e item aceitam um valor só.
 */
export function lerFiltros(doc: IndicatorsDocument, reconhecidos: readonly Par[], deDetalhe: ReadonlySet<string> = new Set()): { f: Filtros; ignorados: Par[] } {
  const f: Filtros = { listas: {}, busca: null, ordem: null, item: null };
  const ignorados: Par[] = [];
  const v11 = doc.schema_version === "1.1";
  for (const [k, v] of reconhecidos) {
    if (!v11 && (deDetalhe.has(k) || deDetalhe.has(`${k}:${v}`))) {
      ignorados.push([k, v]);
      continue;
    }
    if (k === "busca" || k === "ordem" || k === "item") {
      if (f[k] === null) f[k] = v;
      else ignorados.push([k, v]);
    } else (f.listas[k] ??= []).push(v);
  }
  return { f, ignorados };
}

/** Hash da mesma rota com uma chave trocada; o item aberto não é levado. */
export function hashCom(ctx: Contexto, chave: string, valores: string[] | string | null): string {
  const r: Record<string, string[]> = {};
  for (const [k, v] of Object.entries(ctx.f.listas)) if (k !== chave && v.length) r[k] = v;
  for (const k of ["busca", "ordem"] as const) if (k !== chave && ctx.f[k]) r[k] = [ctx.f[k]!];
  if (Array.isArray(valores)) {
    if (valores.length) r[chave] = valores;
  } else if (valores) r[chave] = [valores];
  return hrefRota(ctx.rota, r);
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

export type Linha = { i: number; it: Item };

export function ordenar(linhas: Linha[], ordem: string | null, ordemEstados: readonly string[]): Linha[] {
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

export function textoDetalhe(d: Detail | null | undefined, chave: string): string {
  const v = d?.[chave];
  return typeof v === "string" ? v : "";
}

export function passaBusca(it: Item, busca: string | null): boolean {
  if (!busca) return true;
  const alvo = [it.id, ...(it.reasons ?? []), textoDetalhe(it.detail, "message"), textoDetalhe(it.detail, "text"), textoDetalhe(it.detail, "code")].join("\n").toLowerCase();
  return alvo.includes(busca.toLowerCase());
}

// ------------------------------------------------------------------ valores do documento

/** Campo do documento; null vira "N/A" (o ponteiro continua no data-campo). */
export function valor(ptr: string, v: unknown, classe = ""): HTMLElement {
  if (v === null || v === undefined) return h("span", { "data-campo": ptr, "data-texto": "N/A", class: `sdqe-valor-na${classe ? ` ${classe}` : ""}` }, "N/A");
  if (typeof v === "object") return h("span", { class: `sdqe-mono text-break ${classe}`.trim() }, JSON.stringify(v));
  return campo("span", ptr, v as string | number | boolean, classe || undefined);
}

export const fixo = (texto: string, classe = "text-body-secondary fst-italic") => h("span", { class: classe, "data-fixo": "" }, texto);

/** Campo de detail nos três casos do RF-000: indisponível, null e lista vazia nunca se confundem. */
export function det(it: Item, base: string, chave: string, mono = false): Filho {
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
export function codigos(doc: IndicatorsDocument, base: string, lista: readonly string[] | undefined, chave = "reasons"): Filho {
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

export function blocoEvidencia(doc: IndicatorsDocument, id: string): HTMLElement {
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

export function valorPainel(ptr: string, v: unknown): Filho {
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

export function entradas(doc: IndicatorsDocument, it: Item, base: string, nome: "failure_reviews" | "traceability", titulo: string): Filho {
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

export function abrirItem(doc: IndicatorsDocument, base: string, it: Item, origemBotao: HTMLElement | null, extra: Filho[] = []): void {
  abrirPainel(["Detalhe de ", h("span", { class: "sdqe-mono" }, it.id)], [...corpoItem(doc, base, it), ...extra], origemBotao);
}

export function abrirEvidencias(doc: IndicatorsDocument, titulo: string, ids: readonly string[], origemBotao: HTMLElement): void {
  abrirPainel(["Evidências: ", titulo], [h("p", { class: "text-body-secondary" }, T.hash), ids.map((id) => blocoEvidencia(doc, id))], origemBotao);
}

// ------------------------------------------------------------------ blocos comuns das seções

export interface Contexto {
  rota: NomeRota;
  doc: IndicatorsDocument;
  f: Filtros;
  afetados: ReadonlyMap<string, readonly Quebra[]>;
  v11: boolean;
}

export function botaoEvidencia(ctx: Contexto, titulo: string, ptr: string, ids: readonly string[] | undefined): Filho {
  if (!ids?.length) return null;
  return botaoPainel("Evidência", ptr, (b) => abrirEvidencias(ctx.doc, titulo, ids, b));
}

export function resumo(ctx: Contexto, nome: NomeIndicador, ind: Indicador, sufixo: string): HTMLElement {
  const base = `/indicators/${nome}`;
  const c = classificacao(ind.classification);
  const d = DISPONIBILIDADE[ind.availability];
  const semClass = ["invalido", "ausente", "nao_aplicavel"].includes(ind.availability);
  // o gate não tem valor numérico: a decisão gravada (gate) é a medida, com motivos próprios (M4.6)
  const na = semMedida(ind) && !(nome === "quality_gate" && ind.gate);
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

export function contagens(ctx: Contexto, nome: NomeIndicador, ind: Indicador, chaves: readonly (readonly [string, string, boolean])[]): HTMLElement {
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

export function grafico(nome: NomeIndicador, ind: Indicador, partes: readonly (readonly [string, string, string?])[], descricao: string, id: string): HTMLElement | null {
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
      h("div", { class: "position-relative sdqe-grafico sdqe-grafico-estados" }, h("canvas", { id, role: "img", "aria-label": descricao, "data-grafico-relatorio": nome })),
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
export const PARTES_GRAFICO: Partial<Record<NomeIndicador, readonly (readonly [string, string, string])[]>> = {
  requirement_coverage: [
    ["covered", "Cobertos", "--bs-success"],
    ["partial", "Parciais", "--bs-warning"],
    ["without_test", "Sem teste", "--bs-danger"],
    ["blocked", "Bloqueados", "--bs-secondary"],
    ["manual", "Manuais", "--bs-info"],
    ["not_measured", "Não medidos", "--bs-gray-400"],
  ],
  specification_compliance: [
    ["conforme", "Conformidade comprovada", "--bs-success"],
    ["indicio_conformidade", "Indício de conformidade", "--bs-info"],
    ["conforme_parcial", "Conformidade parcial", "--bs-teal"],
    ["nao_conforme_confirmado", "Não conformidade confirmada", "--bs-danger"],
    ["falha_em_investigacao", "Falha em investigação", "--bs-warning"],
    ["nao_verificado", "Não verificado", "--bs-gray-400"],
  ],
  test_pass_rate: [
    ["passou", "Aprovados", "--bs-success"],
    ["falhou", "Reprovados", "--bs-danger"],
    ["nao_executou", "Não executados", "--bs-gray-400"],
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
// a mutação da spec usa os mesmos estados e cores da mutação de código
PARTES_GRAFICO.specification_mutation_score = PARTES_GRAFICO.code_mutation_score;

export function motivos(ctx: Contexto, nome: NomeIndicador, ind: Indicador): HTMLElement {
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
              (r.items ?? []).map((x, j) => [campo("span", `${base}/reasons/${i}/items/${j}`, x, "badge bg-body-tertiary text-body border sdqe-mono text-wrap text-break text-start"), " "]),
              botaoEvidencia(ctx, r.code, `${base}/reasons/${i}/evidence`, r.evidence),
            ),
          ),
          lim.length ? h("li", { class: "mt-2", "data-limitacoes": "" }, h("div", { class: "fw-semibold" }, icone("bi-exclamation-diamond"), " Limitações"), codigos(ctx.doc, base, lim, "limitations")) : null,
        );
  return h("div", { class: "card mb-3" }, h("div", { class: "card-header" }, h("h3", { class: "card-title" }, "Motivos e limitações")), h("div", { class: "card-body" }, corpo));
}

export function selectFiltro(ctx: Contexto, sec: string, chave: string, rotulo: string, opcoes: readonly (readonly [string, string])[]): HTMLElement {
  const atuais = lista(ctx.f, chave);
  const id = `filtro-${chave}-${sec}`;
  const sel = h(
    "select",
    { class: "form-select form-select-sm", id, "data-filtro": chave },
    h("option", { value: "" }, "Todos"),
    atuais.length > 1 ? h("option", { value: "*", selected: true, disabled: true }, `vários: ${atuais.join(", ")}`) : null,
    opcoes.map(([v, t]) => h("option", { value: v, selected: atuais.length === 1 && atuais[0] === v }, t)),
  ) as HTMLSelectElement;
  sel.addEventListener("change", () => {
    window.location.hash = hashCom(ctx, chave, sel.value ? [sel.value] : []);
  });
  return h("div", { class: "col-sm-6 col-lg" }, h("label", { class: "form-label small mb-1", for: id }, rotulo), sel);
}

export function distintos(linhas: readonly Linha[], chave: string): [string, string][] {
  const out: string[] = [];
  for (const { it } of linhas) {
    const v = it.detail?.[chave];
    if (typeof v === "string" && !out.includes(v)) out.push(v);
  }
  return out.map((v) => [v, v]);
}

export function barraFiltros(ctx: Contexto, sec: string, selects: HTMLElement[]): HTMLElement {
  const id = `busca-${sec}`;
  const busca = h("input", { class: "form-control", id, type: "search", "data-filtro": "busca", placeholder: "ID, código, mensagem ou texto" }) as HTMLInputElement;
  busca.value = ctx.f.busca ?? "";
  busca.addEventListener("change", () => {
    window.location.hash = hashCom(ctx, "busca", busca.value.trim() || null);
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
    window.location.hash = hashCom(ctx, "ordem", ordem.value || null);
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
    h("div", { class: "col-sm-6 col-lg-auto" }, h("a", { class: "btn btn-outline-secondary btn-sm w-100", href: hrefRota(ctx.rota), "data-limpar": "" }, "Limpar filtros")),
  );
}

export function semLinhas(texto: string, limpar: string | null, extra?: Filho): HTMLElement {
  return h(
    "div",
    { class: "text-center text-body-secondary border rounded py-4 small", "data-vazio": "" },
    icone("bi-inbox", "fs-3 d-block mb-1"),
    h("span", { "data-texto-vazio": "" }, texto),
    extra ? h("div", { class: "mt-1" }, extra) : null,
    limpar ? h("div", { class: "mt-2" }, h("a", { class: "btn btn-outline-secondary btn-sm", href: limpar, "data-limpar": "" }, "Limpar filtros")) : null,
  );
}

export function tabela(id: string, legenda: string, cab: readonly string[], ordem: string | null, linhas: HTMLElement[]): HTMLElement {
  const sort = ordem ? (ordem.startsWith("-") ? "descending" : "ascending") : null;
  const col = ordem ? (ordem.endsWith("estado") ? 1 : 0) : -1;
  return h(
    "div",
    // região rolável alcançável pelo teclado (axe scrollable-region-focusable)
    { class: "table-responsive", tabindex: "0", role: "region", "aria-label": legenda },
    h(
      "table",
      { class: "table table-sm table-hover align-middle mb-0", id },
      h("caption", { class: "visually-hidden" }, legenda),
      h("thead", {}, h("tr", {}, cab.map((c, i) => h("th", { scope: "col", "aria-sort": i === col ? sort : null }, c)))),
      h("tbody", {}, linhas),
    ),
  );
}

export function motivoDisponibilidade(nome: NomeIndicador, ind: Indicador): Filho {
  const r = ind.availability_reason;
  if (!r) return null;
  const base = `/indicators/${nome}/availability_reason`;
  return [campo("span", `${base}/message`, r.message), " (", campo("span", `${base}/code`, r.code, "sdqe-mono"), ")"];
}

export function cabecalhoSecao(nome: NomeIndicador, ind: Indicador, idTitulo: string, links: Filho): HTMLElement {
  return h(
    "div",
    { class: "d-flex flex-wrap align-items-baseline gap-2 mb-3 border-bottom pb-2" },
    h("h2", { class: "fs-4 mb-0 me-auto", id: idTitulo }, campo("span", `/indicators/${nome}/label`, ind.label)),
    h("span", { class: "small d-flex flex-wrap gap-2" }, links, h("a", { href: "#/overview" }, icone("bi-arrow-left"), " Voltar ao Overview")),
  );
}

export const card = (titulo: string, corpo: Filho, attrs: Record<string, string> = {}) =>
  h("div", { class: "card mb-3", ...attrs }, h("div", { class: "card-header" }, h("h3", { class: "card-title" }, titulo)), h("div", { class: "card-body" }, corpo));

/** Estados de mutante nas contagens do núcleo (chave em counts, rótulo), na ordem do contrato. */
export const MUTACAO: readonly [string, string][] = [
  ["killed", "Killed"],
  ["survived", "Survived"],
  ["invalid", "Invalid"],
  ["equivalent", "Equivalent"],
  ["indeterminate", "Indeterminado"],
  ["not_measured", "Não medido"],
  ["unclassified", "sem_classificacao"],
];

/** Estados por operador (breakdown.by_operator), comum à mutação de código e à de especificação. */
export function porOperador(ctx: Contexto, nome: "code_mutation_score" | "specification_mutation_score", id: string): HTMLElement {
  const bd = ctx.doc.indicators[nome].breakdown?.by_operator;
  let corpo: Filho;
  if (!ctx.v11) corpo = h("p", { class: "small text-body-secondary mb-0" }, fixo(T.semDetalhe, ""));
  else if (!bd || !Object.keys(bd).length) corpo = h("p", { class: "small text-body-secondary mb-0" }, "O documento não traz estados por operador.");
  else
    corpo = h(
      "div",
      { class: "table-responsive" },
      h(
        "table",
        { class: "table table-sm mb-0", id },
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
              [...MUTACAO.map(([k]) => k), "total"].map((k) => h("td", { class: "text-end" }, typeof (c as Record<string, unknown>)[k] === "number" ? campo("span", ponteiro("indicators", nome, "breakdown", "by_operator", op, k), (c as Record<string, number>)[k]!) : "")),
            ),
          ),
        ),
      ),
    );
  return card("Estados por operador", corpo, { "data-bloco": "operadores" });
}
