// Telas sem relatório: sem dados, documento inválido e rota desconhecida (a página provisória do M3 saiu no M4.6, D-46-06).
import { h, icone } from "../dom";
import type { Problema } from "../validar";

const LIMITE_PROBLEMAS = 50;

function cabecalhoSimples(titulo: string): HTMLElement {
  return h(
    "div",
    { class: "app-content-header" },
    h("div", { class: "container-fluid" }, h("h1", { class: "mb-0 fs-3", id: "titulo-pagina", tabindex: "-1" }, titulo)),
  );
}

function corpo(...filhos: (HTMLElement | null)[]): HTMLElement {
  return h("div", { class: "app-content" }, h("div", { class: "container-fluid" }, filhos));
}

function botaoArquivo(): HTMLElement {
  return h(
    "label",
    { for: "arquivo", class: "btn btn-primary" },
    icone("bi-folder2-open"),
    " Escolher um arquivo indicators.v1.json",
  );
}

export function semDados(): HTMLElement[] {
  return [
    cabecalhoSimples("Nenhum documento carregado"),
    corpo(
      h(
        "div",
        { class: "card", id: "estado-sem-dados", "data-estado-tela": "sem-dados" },
        h(
          "div",
          { class: "card-body" },
          h("p", {}, icone("bi-cloud-slash"), " O arquivo dados.js desta pasta não traz um documento indicators.v1."),
          h("p", { class: "text-body-secondary" }, "Escolha um arquivo gerado por sdqe indicadores. O arquivo é lido só neste navegador; nada é enviado."),
          botaoArquivo(),
        ),
      ),
    ),
  ];
}

export function invalido(problemas: readonly Problema[], origem: string): HTMLElement[] {
  const mostrados = problemas.slice(0, LIMITE_PROBLEMAS);
  return [
    cabecalhoSimples("Documento inválido"),
    corpo(
      h(
        "div",
        { class: "callout callout-secondary sdqe-disp-invalido", id: "estado-invalido", "data-estado-tela": "invalido", role: "alert" },
        h("p", { class: "mb-2" }, icone("bi-shield-x"), " ", h("strong", {}, "O painel recusou o documento"), " e não mostra nenhum indicador. Origem: ", h("span", { class: "sdqe-mono", id: "origem-invalida" }, origem), "."),
        h(
          "ul",
          { class: "mb-2", id: "problemas" },
          mostrados.map((p) => h("li", { "data-caminho": p.caminho }, h("code", {}, p.caminho), " ", h("span", {}, p.mensagem))),
        ),
        problemas.length > LIMITE_PROBLEMAS ? h("p", { class: "small mb-2" }, "Lista cortada nos primeiros problemas; corrija estes e carregue de novo.") : null,
        h("p", { class: "small text-body-secondary mb-2" }, "Contrato esperado: kind \"indicators\", schema_version \"1.0\" ou \"1.1\", indicators_version \"indicators.v1\" (schema sdqe/indicators/1.0)."),
        botaoArquivo(),
      ),
    ),
  ];
}

export function naoEncontrada(caminho: string): HTMLElement[] {
  return [
    cabecalhoSimples("Página não encontrada"),
    corpo(
      h(
        "div",
        { class: "callout callout-secondary", id: "nao-encontrada", "data-estado-tela": "nao-encontrada" },
        h("p", {}, "A rota ", h("span", { class: "sdqe-mono" }, `#/${caminho}`), " não existe neste painel."),
        h("a", { href: "#/overview" }, "Ir para o Overview"),
      ),
    ),
  ];
}
