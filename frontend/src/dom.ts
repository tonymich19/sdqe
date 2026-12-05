// Montagem de DOM sem HTML em texto: todo conteúdo vira nó de texto e todo atributo passa
// por setAttribute. Atributos de evento (on*) são recusados e href só aceita rotas internas.

export type Filho = Node | string | number | null | undefined | false | Filho[];
export type Atributos = Record<string, string | number | boolean | null | undefined>;

export class AtributoProibido extends Error {}

/** Link interno: só fragmentos de rota (#/...) ou arquivos locais da própria pasta (./...). */
export function hrefSeguro(href: string): boolean {
  return /^#\/[^\s]*$/.test(href) || /^\.\/[\w./-]+$/.test(href);
}

export function h(tag: string, atributos: Atributos = {}, ...filhos: Filho[]): HTMLElement {
  const el = document.createElement(tag);
  for (const [nome, valor] of Object.entries(atributos)) {
    if (valor === null || valor === undefined || valor === false) continue;
    if (/^on/i.test(nome) || nome === "srcdoc") throw new AtributoProibido(nome);
    const texto = valor === true ? "" : String(valor);
    if ((nome === "href" || nome === "src" || nome === "action") && !hrefSeguro(texto)) {
      throw new AtributoProibido(`${nome}=${texto}`);
    }
    el.setAttribute(nome, texto);
  }
  anexar(el, filhos);
  return el;
}

export function anexar(pai: Node, filhos: Filho[]): void {
  for (const f of filhos) {
    if (f === null || f === undefined || f === false) continue;
    if (Array.isArray(f)) anexar(pai, f);
    else if (typeof f === "string" || typeof f === "number") pai.appendChild(document.createTextNode(String(f)));
    else pai.appendChild(f);
  }
}

/** Ícone do Bootstrap Icons, decorativo (o estado sempre tem texto ao lado). */
export function icone(nome: string, extra = ""): HTMLElement {
  return h("i", { class: `bi ${nome}${extra ? ` ${extra}` : ""}`, "aria-hidden": "true" });
}

export function limpar(el: Element): void {
  while (el.firstChild) el.removeChild(el.firstChild);
}
