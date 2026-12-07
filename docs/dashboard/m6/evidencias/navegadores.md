# M6, PV-03 — Compatibilidade com Firefox e WebKit (evidência do CI)

Fonte: job `painel` do CI no commit `a4e0ff7` (branch `claude/project-thread-4kxgn7`, PR #22),
job 146300132563, concluído com sucesso em 06/12/2026. Os números abaixo foram copiados do log do
job; nada foi rodado à mão.

| Navegador | Versão (build do Playwright 1.63.0) | Testes | Resultado |
|---|---|---|---|
| Chromium | Chrome for Testing 153.0.8010.12 (chromium v1243) | suíte e2e completa, exceto as capturas visuais (que rodam no job `visual`) | 152 passaram, 4 pulados (os de volume, sem o documento de volume nesse commit) |
| Firefox | 155.0 (firefox v1543) | roteiro `@compat`: 10 testes | 10 passaram |
| WebKit | 26.6 (webkit v2359) | roteiro `@compat`: 10 testes | 10 passaram |

O roteiro `@compat` cobre, nos dois navegadores, por `file://` e com rede bloqueada por rota:

- o Overview completo, sem erro e sem sair de `file://`;
- a navegação por hash, filtro ignorado e página não encontrada;
- o aviso de integridade e conteúdo hostil exibido como texto;
- o seletor de arquivo com documento válido e com documento inválido;
- os seis relatórios (M4.1 a M4.6), cada um abrindo offline, filtrando pelo hash e abrindo o painel
  lateral ou de evidência.

A partir do commit `f72e929`, a medição de volume (`volume-desempenho.spec.ts`, tag `@volume`)
também roda no Firefox e no WebKit; os tempos ficam em [volume.md](volume.md).

Limites: o roteiro `@compat` não repete nesses navegadores a acessibilidade (axe-core) nem as
capturas visuais, que são feitas no Chromium.

No commit `f8f6558` (job 146302966789) o mesmo job passou a gerar o documento de volume: Chromium
157 passaram e 0 pulados; Firefox e WebKit 11 cada (os 10 `@compat` e o PV-01 `@volume`). Tempos em
[volume.md](volume.md).
