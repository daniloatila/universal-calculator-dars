import { createDetachedCapabilitySession } from '../../apps/web/src/capability-session';
import { capabilities } from '../../apps/web/src/capability-catalog';
import { parseCalculationProofFile, serializeCalculationProof } from '../../apps/web/src/calculation-proof';
import type { ToolRequest } from '../../apps/web/src/tool-runtime';

export { parseCalculationProofFile, serializeCalculationProof };
export const version = '0.9.0';
export function listCapabilities() {
  return structuredClone(capabilities);
}

export class DarsError extends Error {
  readonly code: string;
  constructor(code: string) {
    super(code);
    this.name = 'DarsError';
    this.code = code;
  }
}

async function result<T>(value: Promise<T>): Promise<T> {
  try { return await value; }
  catch (error) { throw new DarsError(error instanceof Error ? error.message : 'invalid_response'); }
}

/** Local, lazy worker session. Release it when the host view closes. */
export function openSession() {
  const controller = new AbortController();
  // This library does not own its host application's installation or update policy.
  const session = createDetachedCapabilitySession(controller.signal, () => () => {});
  return {
    evaluate(expression: string, signal?: AbortSignal) {
      return result(session.run({schema:1, module:'standard', operation:'evaluate', input:expression, options:{}}, signal));
    },
    execute(request: ToolRequest, signal?: AbortSignal) {
      return result(session.run(request, signal));
    },
    dataset(file: Blob, options: Record<string, unknown>, budgetBytes: number, signal?: AbortSignal, offset = 0) {
      return result(session.dataset(file, options, budgetBytes, signal, offset));
    },
    close() { controller.abort(); session.dispose(); }
  };
}
