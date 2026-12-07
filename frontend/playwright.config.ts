import { defineConfig, devices, type Project } from "@playwright/test";

// SDQE_NAVEGADORES=firefox,webkit liga os projetos de compatibilidade (só os testes @compat e,
// desde o M6, a medição de volume @volume, PV-01/PV-03).
// O padrão é só Chromium, porque Firefox e WebKit não podem ser baixados em todo ambiente.
const extras = (process.env.SDQE_NAVEGADORES ?? "").split(",").filter(Boolean);
const base = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, colorScheme: "light" as const, trace: "off" as const };
const projetos: Project[] = [{ name: "chromium", use: { ...devices["Desktop Chrome"], ...base } }];
if (extras.includes("firefox")) projetos.push({ name: "firefox", grep: /@compat|@volume/, use: { ...devices["Desktop Firefox"], ...base } });
if (extras.includes("webkit")) projetos.push({ name: "webkit", grep: /@compat|@volume/, use: { ...devices["Desktop Safari"], ...base } });

// SDQE_REFERENCIAS=ci usa as referências gravadas na imagem oficial do Playwright fixada no CI
// (mcr.microsoft.com/playwright:v1.63.0-noble); sem a variável, as do ambiente de desenvolvimento.
const referencias = process.env.SDQE_REFERENCIAS === "ci" ? "referencias-ci" : "referencias";

export default defineConfig({
  testDir: "testes/e2e",
  globalSetup: "./testes/e2e/preparar.ts",
  fullyParallel: true,
  workers: 4,
  reporter: [["list"]],
  snapshotPathTemplate: `testes/e2e/${referencias}/{arg}{ext}`,
  expect: { toHaveScreenshot: { maxDiffPixelRatio: 0.01, animations: "disabled" } },
  use: base,
  projects: projetos,
});
