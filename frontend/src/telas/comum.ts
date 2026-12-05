import { h, icone, type Filho } from "../dom";
import { SEM_MOTIVO } from "../formatar";
import type { Reason } from "../gerado/contrato";
import { ponteiro } from "../selecionar";

/** Texto copiado de um campo do documento, com o JSON Pointer em data-campo. */
export function campo(tag: string, ptr: string, valor: string | number | boolean | null, classe?: string): HTMLElement {
  return h(tag, { "data-campo": ptr, class: classe }, valor === null ? "null" : String(valor));
}

export function selo(texto: string, iconeNome: string, classe = ""): HTMLElement {
  return h("span", { class: `sdqe-selo${classe ? ` ${classe}` : ""}` }, icone(iconeNome), texto);
}

export function marcador(texto: string, iconeNome: string, classe = "", estadoDe?: string, estado?: string): HTMLElement {
  return h(
    "span",
    { class: `sdqe-marcador${classe ? ` ${classe}` : ""}`, "data-estado-de": estadoDe, "data-estado": estado },
    icone(iconeNome),
    texto,
  );
}

/** Lista de itens em fonte mono, separados por vírgula. */
export function itensMono(base: string, itens: readonly string[], limite: number): Filho[] {
  const out: Filho[] = [];
  itens.slice(0, limite).forEach((it, i) => {
    if (i) out.push(", ");
    out.push(campo("span", `${base}/${i}`, it, "sdqe-mono"));
  });
  if (itens.length > limite) out.push(" (lista completa no relatório)");
  return out;
}

/** "Motivo: mensagem (código)", ou o aviso de que o documento não traz motivo. */
export function motivoNa(base: string, motivo: Reason | null | undefined): Filho[] {
  if (!motivo) return [h("span", { class: "sdqe-sem-motivo" }, SEM_MOTIVO)];
  return [
    campo("span", ponteiro(...base.slice(1).split("/"), "message"), motivo.message),
    " (",
    campo("span", ponteiro(...base.slice(1).split("/"), "code"), motivo.code, "sdqe-mono"),
    ")",
  ];
}
