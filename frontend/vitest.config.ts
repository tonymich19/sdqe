import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    include: ["testes/unit/**/*.test.ts"],
    coverage: {
      provider: "v8",
      include: ["src/**/*.ts"],
      exclude: ["src/gerado/**"],
      reporter: ["text", "json-summary"],
      // Meta proposta para o frontend (CA-065): 90% de linhas e funções, 85% de ramos.
      thresholds: { lines: 90, functions: 90, statements: 90, branches: 85 },
    },
  },
});
