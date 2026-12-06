// Painel lateral (offcanvas do Bootstrap, à direita) do Quality Report (RF-006 do M4.1).
// Montado sem o JavaScript do Bootstrap: role dialog, aria-labelledby, foco preso enquanto
// aberto, fecha com o botão, com Esc e clicando fora, e devolve o foco a quem o abriu.
import { h, icone, type Filho } from "./dom";

interface Aberto {
  painel: HTMLElement;
  fundo: HTMLElement;
  origem: HTMLElement | null;
  tecla: (e: KeyboardEvent) => void;
  doc: Document;
}

let aberto: Aberto | null = null;

const FOCAVEIS = 'a[href], button:not([disabled]), input, select, textarea, [tabindex]:not([tabindex="-1"])';

export function painelAberto(): HTMLElement | null {
  return aberto?.painel ?? null;
}

export function fecharPainel(devolverFoco = true): void {
  if (!aberto) return;
  const { painel, fundo, origem, tecla, doc } = aberto;
  aberto = null;
  doc.removeEventListener("keydown", tecla, true);
  painel.remove();
  fundo.remove();
  doc.body.classList.remove("overflow-hidden");
  if (devolverFoco && origem && origem.isConnected) origem.focus();
}

export function abrirPainel(titulo: Filho, corpo: Filho[], origem: HTMLElement | null, doc: Document = document): HTMLElement {
  fecharPainel(false);
  const fechar = h("button", { type: "button", class: "btn-close", "aria-label": "Fechar", id: "painel-fechar" });
  const painel = h(
    "div",
    {
      class: "offcanvas offcanvas-end show sdqe-painel-lateral",
      tabindex: "-1",
      role: "dialog",
      "aria-modal": "true",
      "aria-labelledby": "painel-titulo",
      id: "painel-lateral",
    },
    h("div", { class: "offcanvas-header border-bottom" }, h("h2", { class: "offcanvas-title fs-5", id: "painel-titulo" }, titulo), fechar),
    h("div", { class: "offcanvas-body small", tabindex: "0", role: "region", "aria-label": "Conteúdo do painel" }, corpo),
  );
  const fundo = h("div", { class: "offcanvas-backdrop fade show", id: "painel-fundo" });
  fechar.addEventListener("click", () => fecharPainel());
  fundo.addEventListener("click", () => fecharPainel());
  const tecla = (e: KeyboardEvent) => {
    if (e.key === "Escape") {
      e.preventDefault();
      fecharPainel();
      return;
    }
    if (e.key !== "Tab") return;
    const itens = Array.from(painel.querySelectorAll<HTMLElement>(FOCAVEIS));
    if (!itens.length) return;
    const primeiro = itens[0]!;
    const ultimo = itens[itens.length - 1]!;
    const atual = doc.activeElement;
    if (e.shiftKey && (atual === primeiro || !painel.contains(atual))) {
      e.preventDefault();
      ultimo.focus();
    } else if (!e.shiftKey && (atual === ultimo || !painel.contains(atual))) {
      e.preventDefault();
      primeiro.focus();
    }
  };
  doc.addEventListener("keydown", tecla, true);
  doc.body.append(painel, fundo);
  doc.body.classList.add("overflow-hidden");
  aberto = { painel, fundo, origem, tecla, doc };
  fechar.focus();
  return painel;
}

/** Botão que abre o painel (Detalhe ou Evidência). */
export function botaoPainel(rotulo: "Detalhe" | "Evidência", alvo: string, aoClicar: (b: HTMLElement) => void): HTMLElement {
  const b = h(
    "button",
    { type: "button", class: "btn btn-outline-secondary btn-sm py-0 text-nowrap", "aria-haspopup": "dialog", "data-painel-de": alvo },
    icone(rotulo === "Detalhe" ? "bi-layout-sidebar-inset-reverse" : "bi-file-earmark-code"),
    ` ${rotulo}`,
  );
  b.addEventListener("click", () => aoClicar(b));
  return b;
}
