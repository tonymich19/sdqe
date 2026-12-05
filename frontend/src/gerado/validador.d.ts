// Declaração escrita à mão para o validador gerado (validador.js). Não é gerada.
export interface ErroAjv {
  instancePath: string;
  schemaPath: string;
  keyword: string;
  params: Record<string, unknown>;
  message?: string;
}
export interface FuncaoValidadora {
  (dados: unknown): boolean;
  errors?: ErroAjv[] | null;
}
export const validate: FuncaoValidadora;
export default validate;
