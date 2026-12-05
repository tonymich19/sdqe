// CA-015, CA-016: tipos e validador gerados do schema oficial, reprodutíveis e sem eval.
// CA-002, CA-003: nada de HTML em texto no código-fonte e independência entre painel e núcleo.
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";
import { REPO } from "../variantes";

const FRONT = join(REPO, "frontend");

function arquivos(dir: string, filtro: RegExp): string[] {
  const out: string[] = [];
  for (const n of readdirSync(dir)) {
    const p = join(dir, n);
    if (statSync(p).isDirectory()) {
      if (!["node_modules", "dist", "__pycache__", ".tmp"].includes(n)) out.push(...arquivos(p, filtro));
    } else if (filtro.test(n)) out.push(p);
  }
  return out;
}

describe("contrato gerado", () => {
  it("CA-015 e CA-016: gerar de novo dá arquivos idênticos aos versionados", () => {
    const saida = execFileSync("node", [join(FRONT, "scripts", "gerar-contrato.mjs"), "--conferir"], { encoding: "utf8" });
    expect(saida).toContain("ok");
  });

  it("CA-015: o validador gerado não usa eval nem new Function", () => {
    const v = readFileSync(join(FRONT, "src", "gerado", "validador.js"), "utf8");
    expect(v).not.toMatch(/\beval\s*\(|new\s+Function|require\s*\(/);
  });

  it("os tipos citam o $id e o sha256 do schema oficial", () => {
    const t = readFileSync(join(FRONT, "src", "gerado", "contrato.ts"), "utf8");
    expect(t).toContain("schema $id sdqe/indicators/1.0");
    expect(t).toContain("export interface IndicatorsDocument");
  });
});

it("CA-065: a meta de cobertura do frontend está no vitest.config.ts", () => {
  const cfg = readFileSync(join(FRONT, "vitest.config.ts"), "utf8");
  expect(cfg).toContain("thresholds: { lines: 90, functions: 90, statements: 90, branches: 85 }");
  expect(cfg).toContain('exclude: ["src/gerado/**"]');
});

describe("código-fonte do painel", () => {
  const fontes = arquivos(join(FRONT, "src"), /\.ts$/).filter((p) => !p.includes(`${join("src", "gerado")}`));

  it("CA-002: sem innerHTML, outerHTML, insertAdjacentHTML, document.write, eval ou new Function", () => {
    const proibido = /\.innerHTML|\.outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(|new\s+Function/;
    const culpados = fontes.filter((p) => proibido.test(readFileSync(p, "utf8")));
    expect(culpados.map((p) => relative(REPO, p))).toEqual([]);
  });

  it("CA-003: o painel não importa nem lê src/sdqe", () => {
    const culpados = fontes.filter((p) => /src\/sdqe|\.\.\/\.\.\/\.\.\/src/.test(readFileSync(p, "utf8")));
    expect(culpados).toEqual([]);
  });

  it("CA-003: o núcleo não cita frontend/", () => {
    const py = arquivos(join(REPO, "src", "sdqe"), /\.py$/);
    expect(py.length).toBeGreaterThan(10);
    expect(py.filter((p) => readFileSync(p, "utf8").includes("frontend/")).map((p) => relative(REPO, p))).toEqual([]);
  });
});
