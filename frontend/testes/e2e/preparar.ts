// Monta uma pasta do painel por documento de teste em .tmp/paineis/<nome>/, a partir de um
// único build, trocando só o dados.js (o mesmo formato que o build grava).
import { cpSync, existsSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
// @ts-expect-error módulos .mjs do build
import { montar } from "../../scripts/build.mjs";
// @ts-expect-error módulos .mjs do build
import { conteudoDados } from "../../scripts/dados.mjs";
import { INVALIDAS, REAIS, VALIDAS } from "../variantes";

export const PAINEIS = join(dirname(fileURLToPath(import.meta.url)), "..", "..", ".tmp", "paineis");

export default async function preparar(): Promise<void> {
  const base = join(PAINEIS, "_base");
  rmSync(PAINEIS, { recursive: true, force: true });
  mkdirSync(PAINEIS, { recursive: true });
  await montar({ saida: base });
  const pasta = (nome: string, doc: unknown) => {
    const dir = join(PAINEIS, nome);
    cpSync(base, dir, { recursive: true });
    writeFileSync(join(dir, "dados.js"), conteudoDados(doc));
    return dir;
  };
  for (const [nome, f] of Object.entries({ ...REAIS, ...VALIDAS })) pasta(nome, f());
  for (const [nome, f] of Object.entries(INVALIDAS)) pasta(`invalido-${nome}`, f());
  pasta("sem-dados", null);
  const semArquivo = pasta("sem-dadosjs", null);
  rmSync(join(semArquivo, "dados.js"));
  // estado de carregamento preso: o script do painel não roda
  const carregando = pasta("carregando", REAIS.simulado!());
  writeFileSync(join(carregando, "js", "painel.js"), "// painel desativado para o teste do estado de carregamento\n");
  if (!existsSync(join(PAINEIS, "simulado", "index.html"))) throw new Error("preparação falhou");
}
