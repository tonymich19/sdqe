import { readFileSync } from "node:fs";
import { join } from "node:path";
import { criarPainel, type Painel } from "../../src/app";
import { valorEm } from "../../src/selecionar";
import { REPO } from "../variantes";

const HTML = readFileSync(join(REPO, "frontend", "pagina", "index.html"), "utf8");

/** Monta a página do painel no jsdom (sem os scripts) e renderiza o documento na rota dada. */
export function montar(dados: unknown, hash = "#/overview"): Painel {
  const corpo = HTML.slice(HTML.indexOf("<body"), HTML.lastIndexOf("</body>") + 7).replace(/<script[^>]*><\/script>/g, "");
  document.documentElement.innerHTML = `<head></head>${corpo}`;
  window.location.hash = hash;
  const painel = criarPainel(document.getElementById("conteudo")!, dados);
  painel.render(false);
  return painel;
}

export const $ = (sel: string) => document.querySelector<HTMLElement>(sel);
export const $$ = (sel: string) => Array.from(document.querySelectorAll<HTMLElement>(sel));
export const texto = (sel: string) => ($(sel)?.textContent ?? "").replace(/\s+/g, " ").trim();

/** CA-001: todo elemento com data-campo mostra exatamente o valor do campo do documento. */
export function divergencias(doc: unknown): string[] {
  const erros: string[] = [];
  for (const el of $$("[data-campo]")) {
    const ptr = el.getAttribute("data-campo")!;
    const v = valorEm(doc, ptr);
    const esperado = el.hasAttribute("data-texto") ? el.getAttribute("data-texto") : v === null ? "null" : String(v);
    if (v === undefined) erros.push(`${ptr}: campo não existe no documento`);
    else if (el.textContent !== esperado) erros.push(`${ptr}: mostra ${JSON.stringify(el.textContent)}, documento ${JSON.stringify(v)}`);
  }
  return erros;
}

/** Textos com dígitos fora de um elemento data-campo (números que não vêm do documento). */
export function numerosSemCampo(raiz: Element): string[] {
  const out: string[] = [];
  const andar = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT);
  for (let n = andar.nextNode(); n; n = andar.nextNode()) {
    const t = n.textContent ?? "";
    if (!/\d/.test(t)) continue;
    if (n.parentElement?.closest("[data-campo], [data-campo-formatado], [data-fixo], option, code, .sdqe-mono[data-quebra], [data-quebra]")) continue;
    if (/\bM[2-5]\b/.test(t) && !/\d/.test(t.replace(/\bM[2-5]\b/g, ""))) continue;
    out.push(t.trim());
  }
  return out;
}
