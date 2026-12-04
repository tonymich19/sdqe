// SDQE-GERADO {"requirement": "RF-002", "fingerprint": "df9c9011122713c1", "plan": [{"criterion_id": "CA-003", "automatable": true, "reason": "Função pura com entradas e saída booleana determinísticas.", "test_names": ["CA-003 cliente cadastrado com pedido de 100 tem frete grátis"], "dependencies": ["src/estoque.ts freteGratis"], "manual_script": null, "manual_path": null, "approved_kind": null}, {"criterion_id": "CA-004", "automatable": true, "reason": "Função pura com entradas e saída booleana determinísticas.", "test_names": ["CA-004 cliente não cadastrado com pedido de 150 paga frete"], "dependencies": ["src/estoque.ts freteGratis"], "manual_script": null, "manual_path": null, "approved_kind": null}, {"criterion_id": "CA-006", "automatable": true, "reason": "Função pura com entradas e saída booleana determinísticas.", "test_names": ["CA-006 cliente cadastrado com pedido de 99 paga frete"], "dependencies": ["src/estoque.ts freteGratis"], "manual_script": null, "manual_path": null, "approved_kind": null}]}
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { freteGratis } from '../../src/estoque.ts';

test('CA-003 cliente cadastrado com pedido de 100 tem frete grátis', () => {
  assert.equal(freteGratis(100, true), true);
});

test('CA-004 cliente não cadastrado com pedido de 150 paga frete', () => {
  assert.equal(freteGratis(150, false), false);
});

test('CA-006 cliente cadastrado com pedido de 99 paga frete', () => {
  assert.equal(freteGratis(99, true), false);
});
