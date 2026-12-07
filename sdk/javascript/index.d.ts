export const version: '0.9.1';
export type ModuleId = 'standard' | 'scientific' | 'algebra' | 'calculus' | 'linear_algebra' | 'geometry' |
  'discrete-mathematics' | 'programmer' | 'converter' | 'date-time' | 'financial' | 'investment' | 'loans' |
  'tax' | 'business' | 'statistics' | 'probability' | 'simulation' | 'optimization' | 'physics-engineering' |
  'graph-lab' | 'data-lab';
export interface ToolRequest {
  schema: 1; module: ModuleId; operation: string; input: string; original_input?: string;
  options: Readonly<Record<string, string | number | boolean>>;
}
export interface CalculationProof {
  schema: 1; module: ModuleId | 'linear-algebra'; operation: string; expression: string; normalized: string;
  result: string; exactness: 'exact' | 'symbolic' | 'approximate'; method: string; domain: string;
  formula: string | null; precision: number | null; tolerance: string | null; rounding: string | null;
  error_bound: string | null; engine_version: string; algorithm_version: string;
  options: ToolRequest['options']; units: Readonly<Record<string,string>>; variables: Readonly<Record<string,string>>;
  references: readonly string[]; constraints: readonly string[]; assumptions: readonly string[];
  expression_locale?: string; standard_value?: string; standard_bindings?: Readonly<Record<string,string>>;
  transfer_metrics?: Readonly<Record<string,unknown>>;
}
export interface Capability {
  module: ModuleId; operation: string; description: string; maximumInputBytes: number; maximumTimeMs: number;
  permission: 'local-math' | 'selected-file'; input: 'expression' | 'engine-text' | 'object' | 'file'; algorithm: string;
  parameters: readonly { key: string; kind: string; optional?: boolean }[];
  output: 'CalculationProof'; exactness: 'recorded-by-engine'; units: 'proof.units';
  domain: string; dependencies: readonly string[]; taskClass: 'interactive' | 'scientific' | 'import';
  cancellation: 'terminate-worker';
}
export class DarsError extends Error { readonly code: string; constructor(code: string); }
export function listCapabilities(): Capability[];
export function parseCalculationProofFile(text: string): CalculationProof | null;
export function serializeCalculationProof(proof: CalculationProof): string;
export interface Session {
  evaluate(expression: string, signal?: AbortSignal): Promise<CalculationProof>;
  execute(request: ToolRequest, signal?: AbortSignal): Promise<CalculationProof>;
  dataset(file: Blob, options: Record<string,unknown>, budgetBytes: number, signal?: AbortSignal, offset?: number):
    Promise<{page: Record<string,unknown>; profile: Record<string,unknown>; proof: CalculationProof; estimatedPeak: number}>;
  close(): void;
}
export function openSession(): Session;
