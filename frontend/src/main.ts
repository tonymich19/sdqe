// Ponto de entrada do painel (script clássico, IIFE). Liga o estado à página.
import { criarPainel } from "./app";

function iniciar(): void {
  const conteudo = document.getElementById("conteudo");
  if (!conteudo) return;
  const dados = (window as unknown as { SDQE_INDICADORES?: unknown }).SDQE_INDICADORES;
  const painel = criarPainel(conteudo, dados);
  painel.render(false);
  window.addEventListener("hashchange", () => painel.render(true));
  const entrada = document.getElementById("arquivo") as HTMLInputElement | null;
  entrada?.addEventListener("change", () => {
    const arquivo = entrada.files?.[0];
    if (!arquivo) return;
    if (!/^#\/?(overview)?(\?|$)/.test(window.location.hash)) window.location.hash = "#/overview";
    painel.carregarArquivo(arquivo);
    entrada.value = "";
  });
  (window as unknown as { SDQE_PAINEL?: unknown }).SDQE_PAINEL = { versao: "m3" };
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
else iniciar();
