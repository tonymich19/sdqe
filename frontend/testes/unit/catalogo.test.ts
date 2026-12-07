// RF-009 do M4.1: grupo "Tabelas, filtros e painel lateral" no catálogo e tema sem mudança.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { REPO } from "../variantes";

const DS = join(REPO, "design-system");
const sha = (p: string) => createHash("sha256").update(readFileSync(p)).digest("hex");

describe("RF-009: catálogo do Design System", () => {
  it("CA-079: grupo com tabela, painel lateral, busca, seleção e abas, cada um com a classe e o arquivo de origem", () => {
    const html = readFileSync(join(DS, "adminlte-design-system", "design-system.html"), "utf8");
    document.documentElement.innerHTML = html.slice(html.indexOf("<body"), html.lastIndexOf("</body>") + 7);
    const g = document.getElementById("g-tabelas")!;
    expect(g.querySelector(".ds-grupo-titulo")!.textContent).toBe("Tabelas, filtros e painel lateral");
    const specs = Array.from(g.querySelectorAll(".ds-spec")).map((s) => ({
      nome: s.querySelector(".ds-spec-nome")!.textContent,
      classe: s.querySelector(".ds-meta code")!.textContent,
      origem: s.querySelector(".ds-meta .ds-nota")!.textContent!,
    }));
    expect(specs.map((s) => s.nome)).toEqual(["Tabela compacta com destaque de linha", "Busca", "Seleção", "Abas", "Painel lateral"]);
    expect(specs.map((s) => s.classe)).toEqual([
      "table.table.table-sm.table-hover",
      ".input-group.input-group-sm > .input-group-text + .form-control",
      "select.form-select.form-select-sm",
      ".nav.nav-pills > .nav-link",
      ".offcanvas.offcanvas-end",
    ]);
    for (const s of specs) {
      const arquivo = /origem: (\S+)/.exec(s.origem)![1]!;
      expect(readFileSync(join(DS, "adminlte-design-system", arquivo), "utf8").length).toBeGreaterThan(0);
    }
    expect(g.querySelector("table.table.table-sm.table-hover")).not.toBeNull();
    expect(g.querySelector(".offcanvas.offcanvas-end")).not.toBeNull();
    expect(g.querySelector(".input-group .form-control")).not.toBeNull();
    expect(g.querySelector("select.form-select")).not.toBeNull();
    expect(g.querySelector(".nav.nav-pills .nav-link")).not.toBeNull();
  });
  it("CA-080: o tema aprovado no M2 (sdqe.scss e sdqe.min.css) não mudou", () => {
    // hashes do commit 76f76b1 (M2 aprovado e mergeado)
    expect(sha(join(DS, "ferramentas", "scss", "sdqe.scss"))).toBe("21407711254b66b1a0842e2d499ab42a870a4154347396cd3470b7dc2baa2426");
    expect(sha(join(DS, "adminlte-design-system", "assets", "sdqe", "css", "sdqe.min.css"))).toBe("6a76ed85cedb7d7356c93aaea57c6b6f162d374813e71e24195ceae57fb7fa82");
  });
});
