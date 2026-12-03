// Aplicação mínima usada como fixture dos testes do SDQE.
export function reservar(quantidade: number, estoque: number): boolean {
  return quantidade > 0 && quantidade <= estoque;
}

export function freteGratis(valor: number, cadastrado: boolean): boolean {
  const limite: Array<number> = [100];
  return cadastrado && valor >= limite[0];
}
