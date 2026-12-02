import { openSession, type CalculationProof } from './index.js';

const session = openSession();
try {
  const proof: CalculationProof = await session.evaluate('9007199254740993+1/3');
  console.log(proof.result);
} finally {
  session.close();
}
