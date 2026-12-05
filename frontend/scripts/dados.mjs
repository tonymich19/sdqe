// Grava dados.js a partir de um documento JSON, com escape de <, >, &, U+2028 e U+2029, para que
// nenhum texto do documento feche um <script> nem quebre o JavaScript.
export function jsonSeguro(valor) {
  return JSON.stringify(valor)
    .replace(/</g, "\\u003c")
    .replace(/>/g, "\\u003e")
    .replace(/&/g, "\\u0026")
    .replace(/\u2028/g, "\\u2028")
    .replace(/\u2029/g, "\\u2029");
}

/** Conteúdo de dados.js; documento null grava um dados.js sem documento (tela "sem dados"). */
export function conteudoDados(doc) {
  if (doc === null) return "// dados.js sem documento: o painel mostra a tela para escolher um arquivo.\n";
  return `window.SDQE_INDICADORES = Object.freeze(${jsonSeguro(doc)});\n`;
}
