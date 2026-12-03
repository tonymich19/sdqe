// SDQE-GERADO {"requirement": "RF-001", "fingerprint": "3f4baaa28234b741", "plan": [{"criterion_id": "CA-001", "automatable": true, "reason": null, "test_names": ["CA-001 recusa reserva de 6 unidades com 5 em estoque"]}, {"criterion_id": "CA-002", "automatable": true, "reason": null, "test_names": ["CA-002 aceita reserva de 5 unidades com 5 em estoque"]}]}
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { reservar } from '../../src/estoque.ts';

test('CA-001 recusa reserva de 6 unidades com 5 em estoque', () => {
  assert.equal(reservar(6, 5), false);
});

test('CA-002 aceita reserva de 5 unidades com 5 em estoque', () => {
  assert.equal(reservar(5, 5), true);
});
