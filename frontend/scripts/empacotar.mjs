// M5 (RF-009, D-M5-01): copia os arquivos estáticos do painel (build sem documento, sem dados.js)
// para src/sdqe/painel/estatico/, que vai no pacote Python, com MANIFESTO.json (caminho e sha256
// de cada arquivo). `sdqe painel` confere o manifesto antes de copiar.
// Uso: node scripts/empacotar.mjs            grava a pasta
//      node scripts/empacotar.mjs --conferir confere que a pasta versionada é igual a um build novo
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { montar } from "./build.mjs";

const here = dirname(fileURLToPath(import.meta.url));
export const DESTINO = join(here, "..", "..", "src", "sdqe", "painel", "estatico");
const MANIFESTO = "MANIFESTO.json";

function arquivos(dir) {
  const out = [];
  const andar = (d) => {
    for (const nome of readdirSync(d).sort()) {
      const p = join(d, nome);
      if (statSync(p).isDirectory()) andar(p);
      else out.push(relative(dir, p).split(sep).join("/"));
    }
  };
  andar(dir);
  return out.sort();
}

const sha = (p) => createHash("sha256").update(readFileSync(p)).digest("hex");

export function manifesto(dir) {
  const files = {};
  for (const f of arquivos(dir)) if (f !== MANIFESTO) files[f] = sha(join(dir, f));
  return { formato: 1, gerado_por: "frontend/scripts/empacotar.mjs", arquivos: files };
}

async function buildSemDados() {
  const tmp = mkdtempSync(join(tmpdir(), "sdqe-estatico-"));
  const saida = join(tmp, "painel");
  await montar({ saida, semDados: true });
  rmSync(join(saida, "dados.js"));
  writeFileSync(join(saida, MANIFESTO), JSON.stringify(manifesto(saida), null, 2) + "\n");
  return { tmp, saida };
}

async function principal() {
  const conferir = process.argv.includes("--conferir");
  const { tmp, saida } = await buildSemDados();
  try {
    if (!conferir) {
      rmSync(DESTINO, { recursive: true, force: true });
      cpSync(saida, DESTINO, { recursive: true });
      console.log(`estáticos gravados em ${DESTINO} (${arquivos(DESTINO).length} arquivos)`);
      return 0;
    }
    if (!existsSync(DESTINO)) {
      console.log(`pasta ausente: ${DESTINO}`);
      return 1;
    }
    const novo = arquivos(saida);
    const atual = arquivos(DESTINO);
    const dif = [];
    for (const f of new Set([...novo, ...atual])) {
      if (!novo.includes(f)) dif.push(`sobrando: ${f}`);
      else if (!atual.includes(f)) dif.push(`faltando: ${f}`);
      else if (sha(join(saida, f)) !== sha(join(DESTINO, f))) dif.push(`diferente: ${f}`);
    }
    if (dif.length) {
      console.log(dif.join("\n"));
      console.log("src/sdqe/painel/estatico/ não é igual ao build atual: rode npm run empacotar");
      return 1;
    }
    console.log("estáticos conferidos: iguais ao build atual");
    return 0;
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) process.exitCode = await principal();
