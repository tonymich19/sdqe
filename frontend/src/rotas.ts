// Navegação por hash (#/rota?chave=v1,v2&outra=v) e filtros dos atalhos de investigação.
// Cada rota aceita só as chaves e valores da sua lista; o resto é mostrado como ignorado.

export type NomeRota = "overview" | "qualidade" | "rastreabilidade" | "execucao" | "mutacao-spec" | "impacto" | "quality-gate";

/** Chave de texto livre (busca, código, item...): aceita qualquer valor não vazio. */
export const LIVRE = "*livre*" as const;

export interface DefRota {
  titulo: string;
  icone: string;
  filtros: Record<string, readonly string[] | typeof LIVRE>;
}

export const ESTADOS_CONFORMIDADE = [
  "conforme",
  "indicio_conformidade",
  "conforme_parcial",
  "nao_conforme_confirmado",
  "falha_em_investigacao",
  "nao_verificado",
] as const;

/** Estados de mutante como o núcleo os grava (inclui "Não medido", com espaço e acento). */
export const ESTADOS_MUTANTE = ["Killed", "Survived", "Invalid", "Equivalent", "Indeterminado", "Não medido", "sem_classificacao"] as const;
/** Estados de cobertura de critério como o núcleo os grava (coverage.json). */
export const ESTADOS_COBERTURA = ["coberto", "coberto_parcial", "sem_teste", "bloqueado_critical", "avaliacao_humana", "nao_medido", "nao_aplicavel"] as const;
export const SEVERIDADES = ["Critical", "Warning", "Info"] as const;
export const INDICADORES_QUALIDADE = ["specification_quality", "specification_compliance", "code_mutation_score"] as const;

export const ROTAS: Record<NomeRota, DefRota> = {
  overview: { titulo: "Overview", icone: "bi-grid-1x2", filtros: {} },
  qualidade: {
    titulo: "Quality Report",
    icone: "bi-clipboard-check",
    filtros: {
      indicador: INDICADORES_QUALIDADE,
      tipo: ["alerta", "bloqueado"],
      severidade: SEVERIDADES,
      codigo: LIVRE,
      canal: LIVRE,
      operador: LIVRE,
      estado: [...ESTADOS_CONFORMIDADE, ...ESTADOS_MUTANTE],
      busca: LIVRE,
      ordem: ["id", "-id", "estado", "-estado"],
      item: LIVRE,
    },
  },
  rastreabilidade: {
    titulo: "Traceability Matrix",
    icone: "bi-diagram-3",
    filtros: { estado: ESTADOS_COBERTURA, requisito: LIVRE, relacao: ["inferida", "confirmada"], busca: LIVRE, ordem: ["id", "-id", "estado", "-estado"], item: LIVRE },
  },
  execucao: {
    titulo: "Test Execution",
    icone: "bi-play-circle",
    filtros: { estado: ["passou", "falhou", "nao_executou"], criterio: LIVRE, origem: ["codigo", "teste", "spec", "sem_classificacao"], busca: LIVRE, ordem: ["id", "-id", "estado", "-estado"], item: LIVRE },
  },
  "mutacao-spec": {
    titulo: "Specification Mutation",
    icone: "bi-bug",
    filtros: { estado: ESTADOS_MUTANTE, operador: LIVRE, requisito: LIVRE, criterio: LIVRE, busca: LIVRE, ordem: ["id", "-id", "estado", "-estado"], item: LIVRE },
  },
  impacto: { titulo: "Change Impact", icone: "bi-arrow-left-right", filtros: { mudanca: ["adicionado", "alterado", "removido"], requisito: LIVRE, busca: LIVRE, ordem: ["id", "-id", "estado", "-estado"] } },
  "quality-gate": { titulo: "Quality Gate", icone: "bi-shield-check", filtros: { motivo: LIVRE, busca: LIVRE } },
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
    if (aceitos === LIVRE) {
      // texto livre: o valor inteiro (com vírgulas) é um só
      const v = decodificar(i < 0 ? "" : parte.slice(i + 1));
      if (v !== "") reconhecidos.push([chave, v]);
      else ignorados.push([chave, v]);
      continue;
    }
    for (const v of valores) {
      if (aceitos && aceitos.includes(v)) reconhecidos.push([chave, v]);
      else ignorados.push([chave, v]);
    }
  }
  return { tipo: "rota", nome, reconhecidos, ignorados };
}

export function hrefRota(nome: NomeRota, filtros: Record<string, readonly string[]> = {}): string {
  const cod = (v: string) => encodeURIComponent(v).replace(/%2C/g, ",").replace(/%3E/gi, ">").replace(/%3A/gi, ":").replace(/%2F/gi, "/");
  const consulta = Object.entries(filtros)
    .filter(([, vs]) => vs.length)
    .map(([k, vs]) => `${k}=${vs.map(cod).join(",")}`)
    .join("&");
  return `#/${nome}${consulta ? `?${consulta}` : ""}`;
}
