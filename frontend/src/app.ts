// Estado do painel e renderização por rota. Sem acesso à rede: o documento vem de dados.js
// (window.SDQE_INDICADORES) ou de um arquivo escolhido pela pessoa.
import { anexar, h, icone, limpar } from "./dom";
import { conferirReferencias } from "./evidencias";
import { origem as visualOrigem } from "./formatar";
import type { IndicatorsDocument } from "./gerado/contrato";
import { desenharGraficos, desenharGraficosQualidade, destruirGraficos } from "./graficos";
import { fecharPainel } from "./painel-lateral";
import { lerHash, ROTAS, type Rota } from "./rotas";
import { invalido, naoEncontrada, pendente, semDados } from "./telas/estados";
import { overview } from "./telas/overview";
import { abrirItemDoHash, lerFiltros, qualidade } from "./telas/qualidade";
import * as exec from "./telas/execucao";
import { impacto } from "./telas/impacto";
import * as mspec from "./telas/mutacao-spec";
import * as matriz from "./telas/rastreabilidade";
import { lerJson, LIMITE_BYTES, validarDocumento, type Problema } from "./validar";

/** Rotas com tela implementada; as demais mostram a página "pendente" do M3. */
export const ROTAS_PRONTAS: readonly string[] = ["overview", "qualidade", "rastreabilidade", "execucao", "mutacao-spec", "impacto"];

export type Estado =
  | { tipo: "sem-dados" }
  | { tipo: "valido"; doc: IndicatorsDocument; origem: string }
  | { tipo: "invalido"; problemas: Problema[]; origem: string };

export interface Painel {
  estado: Estado;
  render(foco?: boolean): void;
  carregarTexto(texto: string, nome: string): void;
  carregarArquivo(arquivo: File): void;
}

export function estadoInicial(dados: unknown): Estado {
  if (dados === undefined || dados === null) return { tipo: "sem-dados" };
  const r = validarDocumento(dados);
  return r.ok ? { tipo: "valido", doc: r.doc, origem: "dados.js" } : { tipo: "invalido", problemas: r.problemas, origem: "dados.js" };
}

function tituloRota(rota: Rota): string {
  return rota.tipo === "desconhecida" ? "Página não encontrada" : ROTAS[rota.nome].titulo;
}

export function atualizarSidebar(rota: Rota, doc: Document = document): void {
  for (const a of Array.from(doc.querySelectorAll<HTMLAnchorElement>("#navigation a[data-rota]"))) {
    const ativo = rota.tipo === "rota" && a.dataset.rota === rota.nome;
    a.classList.toggle("active", ativo);
    if (ativo) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
}

export function atualizarBarra(estado: Estado, doc: Document = document): void {
  const origemEl = doc.getElementById("origem-dados");
  const fonteEl = doc.getElementById("fonte-documento");
  if (origemEl) {
    limpar(origemEl);
    if (estado.tipo === "valido") {
      const o = visualOrigem(estado.doc.project.data_origin);
      const enfase = estado.doc.project.data_origin === "simulado" ? "text-warning-emphasis" : "";
      anexar(origemEl, [
        "Origem dos dados: ",
        h("span", { class: `sdqe-selo ${enfase}`, "data-campo": "/project/data_origin", "data-texto": o.texto }, icone(o.icone), o.texto),
      ]);
    }
  }
  if (fonteEl) {
    limpar(fonteEl);
    if (estado.tipo !== "sem-dados") anexar(fonteEl, ["Fonte: ", h("span", { class: "sdqe-mono", id: "fonte-nome" }, estado.origem)]);
  }
}

export function criarPainel(conteudo: HTMLElement, dados: unknown, win: Window = window): Painel {
  const painel: Painel = {
    estado: estadoInicial(dados),
    render(foco = false) {
      const rota = lerHash(win.location.hash);
      destruirGraficos();
      fecharPainel(false);
      limpar(conteudo);
      conteudo.removeAttribute("aria-busy");
      let telas: HTMLElement[];
      if (rota.tipo === "desconhecida") telas = naoEncontrada(rota.caminho);
      else if (!ROTAS_PRONTAS.includes(rota.nome)) telas = pendente(rota.nome, rota.reconhecidos, rota.ignorados);
      else if (painel.estado.tipo === "sem-dados") telas = semDados();
      else if (painel.estado.tipo === "invalido") telas = invalido(painel.estado.problemas, painel.estado.origem);
      else if (rota.nome === "qualidade") telas = qualidade(painel.estado.doc, conferirReferencias(painel.estado.doc), rota.reconhecidos, rota.ignorados);
      else if (rota.nome === "rastreabilidade") telas = matriz.rastreabilidade(painel.estado.doc, conferirReferencias(painel.estado.doc), rota.reconhecidos, rota.ignorados);
      else if (rota.nome === "execucao") telas = exec.execucao(painel.estado.doc, conferirReferencias(painel.estado.doc), rota.reconhecidos, rota.ignorados);
      else if (rota.nome === "mutacao-spec") telas = mspec.mutacaoSpec(painel.estado.doc, conferirReferencias(painel.estado.doc), rota.reconhecidos, rota.ignorados);
      else if (rota.nome === "impacto") telas = impacto(painel.estado.doc, conferirReferencias(painel.estado.doc), rota.reconhecidos, rota.ignorados);
      else telas = overview(painel.estado.doc, conferirReferencias(painel.estado.doc));
      anexar(conteudo, telas);
      win.document.title = `${tituloRota(rota)} · SDQE`;
      atualizarSidebar(rota, win.document);
      atualizarBarra(painel.estado, win.document);
      if (painel.estado.tipo === "valido" && rota.tipo === "rota" && rota.nome === "overview") desenharGraficos(painel.estado.doc, conteudo);
      if (foco) win.document.getElementById("titulo-pagina")?.focus();
      if (painel.estado.tipo === "valido" && rota.tipo === "rota" && rota.nome === "qualidade") {
        desenharGraficosQualidade(painel.estado.doc, conteudo);
        abrirItemDoHash(painel.estado.doc, lerFiltros(painel.estado.doc, rota.reconhecidos).f);
      }
      if (painel.estado.tipo === "valido" && rota.tipo === "rota" && rota.nome === "rastreabilidade") {
        const doc = painel.estado.doc;
        desenharGraficosQualidade(doc, conteudo);
        matriz.abrirItemDoHash(doc, matriz.lerFiltros(doc, rota.reconhecidos).f, conferirReferencias(doc));
      }
      if (painel.estado.tipo === "valido" && rota.tipo === "rota" && rota.nome === "execucao") {
        const doc = painel.estado.doc;
        desenharGraficosQualidade(doc, conteudo);
        exec.abrirItemDoHash(doc, exec.lerFiltros(doc, rota.reconhecidos).f, conferirReferencias(doc));
      }
      if (painel.estado.tipo === "valido" && rota.tipo === "rota" && rota.nome === "mutacao-spec") {
        const doc = painel.estado.doc;
        desenharGraficosQualidade(doc, conteudo);
        mspec.abrirItemDoHash(doc, mspec.lerFiltros(doc, rota.reconhecidos).f);
      }
    },
    carregarTexto(texto, nome) {
      const r = lerJson(texto);
      painel.estado = r.ok ? { tipo: "valido", doc: r.doc, origem: nome } : { tipo: "invalido", problemas: r.problemas, origem: nome };
      painel.render(true);
    },
    carregarArquivo(arquivo) {
      if (arquivo.size > LIMITE_BYTES) {
        painel.estado = { tipo: "invalido", problemas: [{ caminho: "/", mensagem: "arquivo maior que 20 MB" }], origem: arquivo.name };
        painel.render(true);
        return;
      }
      limpar(conteudo);
      conteudo.setAttribute("aria-busy", "true");
      anexar(conteudo, [carregando()]);
      const leitor = new FileReader();
      leitor.onload = () => painel.carregarTexto(String(leitor.result ?? ""), arquivo.name);
      leitor.onerror = () => {
        painel.estado = { tipo: "invalido", problemas: [{ caminho: "/", mensagem: "o arquivo não pôde ser lido" }], origem: arquivo.name };
        painel.render(true);
      };
      leitor.readAsText(arquivo);
    },
  };
  return painel;
}

export function carregando(): HTMLElement {
  return h(
    "div",
    { class: "d-flex align-items-center gap-2 p-4", role: "status", id: "carregando" },
    h("span", { class: "spinner-border spinner-border-sm", "aria-hidden": "true" }),
    h("span", {}, "Carregando o documento…"),
  );
}
