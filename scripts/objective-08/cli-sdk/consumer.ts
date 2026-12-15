import {
  listCapabilities, openSession, parseCalculationProofFile, serializeCalculationProof,
  type CalculationProof, type ToolRequest,
} from '@dars-calculator/sdk';

export async function exercise(requests: ToolRequest[]) {
  const session = openSession();
  const results: CalculationProof[] = [];
  try {
    const catalog = listCapabilities();
    for (const request of requests) {
      const proof = request.module === 'data-lab'
        ? (await session.dataset(new Blob([request.input]), request.options, 4 * 1024 * 1024)).proof
        : await session.execute(request);
      const stored = parseCalculationProofFile(serializeCalculationProof(proof));
      if (!stored || stored.result !== proof.result) throw new Error('Proof serialization failed');
      results.push(stored);
    }
    return { catalog, results };
  } finally {
    session.close();
  }
}
