# Especificação de demonstração do SDQE (domínio fictício; valores ilustrativos, não são regras das aplicações do hackathon)

## RF-001 — Reserva limitada ao estoque

### Descrição
Uma reserva só pode ser feita se houver estoque suficiente.

### Critérios de aceite
- CA-001: Ao reservar 6 unidades de um item com 5 em estoque, a reserva deve ser recusada.
- CA-002: Ao reservar 5 unidades de um item com 5 em estoque, a reserva deve ser aceita.

## RF-002 — Frete grátis

### Descrição
Pedidos de clientes cadastrados com valor de pelo menos 100 têm frete grátis.

### Critérios de aceite
- CA-003: Dado um cliente cadastrado, quando o pedido vale 100, então o frete é grátis.
- CA-004: Dado um cliente não cadastrado, quando o pedido vale 150, então o frete é cobrado.
- CA-006: Dado um cliente cadastrado, quando o pedido vale 99,90, então o frete é cobrado.

## RF-003 — Prazo de entrega

### Descrição
A entrega deve ser rápida.

### Critérios de aceite
- CA-005: Ao confirmar o pedido, a entrega deve ocorrer em prazo razoável.
