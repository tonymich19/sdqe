# Painel do SDQE: Overview (M3)

Painel estático que lê só o contrato `indicators.v1` e abre por `file://`, sem servidor e sem
rede. Especificação: [`docs/dashboard/m3/requisitos.md`](../docs/dashboard/m3/requisitos.md).
Entrega e resultados: [`docs/dashboard/m3/entrega.md`](../docs/dashboard/m3/entrega.md).

Node só para quem mantém o painel; quem usa o SDQE não precisa dele.

```bash
cd frontend
npm ci
npm run build                                  # dist/ com o documento simulado do M2
node scripts/build.mjs --dados caminho/indicators.v1.json --saida /tmp/painel
npm run verificar                              # gerar:conferir, tipos, unidade+cobertura, build, E2E
```

Abra `dist/index.html` no navegador. Também dá para escolher outro `indicators.v1.json` pelo
botão "Abrir documento JSON"; o arquivo é lido só no navegador.

| Pasta | O que tem |
|---|---|
| `src/gerado/` | tipos (`contrato.ts`) e validador Ajv standalone (`validador.js`) gerados de `docs/schemas/indicators.v1.schema.json` por `npm run gerar`; não edite à mão |
| `src/` | carregamento, validação, integridade das evidências, rotas e filtros, telas |
| `pagina/index.html` | página com CSP, sem script inline |
| `estilos/painel.scss` | o tema aprovado no M2, sem mudança, mais o ajuste da fonte local |
| `testes/unit/` | Vitest (jsdom): unidade, contrato e telas |
| `testes/e2e/` | Playwright (Chromium, `file://`): E2E, acessibilidade (axe-core), offline, XSS, regressão visual |
| `testes/variantes.ts` | documentos de teste montados a partir do simulado do M2 |
| `testes/dados/` | documentos reais das demos Python e TypeScript gerados por `sdqe indicadores` |

O comando `sdqe painel` (M5) e as telas detalhadas (M4) não fazem parte deste milestone.
