import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "testes/e2e",
  globalSetup: "./testes/e2e/preparar.ts",
  fullyParallel: true,
  workers: 4,
  reporter: [["list"]],
  snapshotPathTemplate: "testes/e2e/referencias/{arg}{ext}",
  expect: { toHaveScreenshot: { maxDiffPixelRatio: 0.01, animations: "disabled" } },
  use: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, colorScheme: "light", trace: "off" },
});
