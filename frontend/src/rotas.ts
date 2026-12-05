// Navegação por hash (#/rota?chave=v1,v2&outra=v) e filtros dos atalhos de investigação.
// Cada rota aceita só as chaves e valores da sua lista; o resto é mostrado como ignorado.

export type NomeRota = "overview" | "qualidade" | "rastreabilidade" | "execucao" | "mutacao-spec" | "impacto" | "quality-gate";

export interface DefRota {
  titulo: string;
  icone: string;
  filtros: Record<string, readonly string[]>;
}

const ESTADOS_CONFORMIDADE = [
  "conforme",
  "conforme_parcial",
  "indicio_conformidade",
  "falha_em_investigacao",
  "nao_conforme_confirmado",
  "nao_verificado",
] as const;

export const ROTAS: Record<NomeRota, DefRota> = {
  overview: { titulo: "Overview", icone: "bi-grid-1x2", filtros: {} },
  qualidade: {
    titulo: "Quality Report",
    icone: "bi-clipboard-check",
    filtros: {
      indicador: ["specification_quality", "specification_compliance", "code_mutation_score"],
      tipo: ["alerta"],
      estado: [...ESTADOS_CONFORMIDADE, "Survived"],
    },
  },
  rastreabilidade: {
    titulo: "Traceability Matrix",
    icone: "bi-diagram-3",
    filtros: { estado: ["coberto", "coberto_parcial", "sem_teste", "bloqueado", "manual", "nao_medido"] },
  },
  execucao: { titulo: "Test Execution", icone: "bi-play-circle", filtros: { estado: ["passou", "falhou", "nao_executou"] } },
  "mutacao-spec": {
    titulo: "Specification Mutation",
    icone: "bi-bug",
    filtros: { estado: ["Killed", "Survived", "Equivalent", "Invalid", "Indeterminado", "NaoMedido"] },
  },
  impacto: { titulo: "Change Impact", icone: "bi-arrow-left-right", filtros: {} },
  "quality-gate": { titulo: "Quality Gate", icone: "bi-shield-check", filtros: {} },
};

export type Par = readonly [chave: string, valor: string];

export type Rota =
  | { tipo: "rota"; nome: NomeRota; reconhecidos: Par[]; ignorados: Par[] }
  | { tipo: "desconhecida"; caminho: string };

function decodificar(s: string): string {
  try {
    return decodeURIComponent(s.replace(/\+/g, " "));
  } catch {
    return s;
  }
}

export function lerHash(hash: string): Rota {
  const semCerquilha = hash.replace(/^#/, "");
  const [caminhoBruto = "", consulta = ""] = semCerquilha.split("?", 2) as [string?, string?];
  const caminho = decodificar(caminhoBruto).replace(/^\/+/, "").replace(/\/+$/, "");
  const nome = (caminho === "" ? "overview" : caminho) as NomeRota;
  if (!Object.prototype.hasOwnProperty.call(ROTAS, nome)) return { tipo: "desconhecida", caminho };
  const def = ROTAS[nome];
  const reconhecidos: Par[] = [];
  const ignorados: Par[] = [];
  for (const parte of consulta.split("&")) {
    if (!parte) continue;
    const i = parte.indexOf("=");
    const chave = decodificar(i < 0 ? parte : parte.slice(0, i));
    const valores = (i < 0 ? "" : parte.slice(i + 1)).split(",").map(decodificar);
    const aceitos = Object.prototype.hasOwnProperty.call(def.filtros, chave) ? def.filtros[chave] : undefined;
    for (const v of valores) {
      if (aceitos && aceitos.includes(v)) reconhecidos.push([chave, v]);
      else ignorados.push([chave, v]);
    }
  }
  return { tipo: "rota", nome, reconhecidos, ignorados };
}

export function hrefRota(nome: NomeRota, filtros: Record<string, readonly string[]> = {}): string {
  const consulta = Object.entries(filtros)
    .map(([k, vs]) => `${k}=${vs.join(",")}`)
    .join("&");
  return `#/${nome}${consulta ? `?${consulta}` : ""}`;
}
