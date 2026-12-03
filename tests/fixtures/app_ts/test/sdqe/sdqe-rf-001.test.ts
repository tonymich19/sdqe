import { test } from "node:test";
import assert from "node:assert/strict";
import { reservar, freteGratis } from "../../src/estoque.ts";

test("CA-001 recusa acima do estoque", () => {
  assert.equal(reservar(6, 5), false);
});

test("CA-002 aceita igual ao estoque", () => {
  assert.equal(reservar(5, 5), true);
});

test("CA-003 cadastrado com 100 tem frete grátis", () => {
  assert.equal(freteGratis(100, true), true);
});
