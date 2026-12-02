/** Exact, bounded rational arithmetic for verifying enclosure and comparison metadata.
 * The reported calculation itself always comes from Rust. */
export type Fraction = readonly [bigint, bigint];
export type Range = readonly [Fraction, Fraction];
const bitLimit = 16384;
const limit = 1n << BigInt(bitLimit);
const zero: Fraction = [0n, 1n];

function reduced(n: bigint, d: bigint): Fraction {
  if (d === 0n) throw new Error('domain');
  if (d < 0n) { n = -n; d = -d; }
  let a = n < 0n ? -n : n, b = d;
  while (b !== 0n) [a,b] = [b,a % b];
  n /= a; d /= a;
  if (n <= -limit || n >= limit || d >= limit) throw new Error('limit');
  return [n,d];
}
export function fraction(text: string): Fraction {
  if (typeof text !== 'string' || text.length > 9900) throw new Error('domain');
  const ratio = /^([+-]?\d{1,4933})\/([1-9]\d{0,4932})$/u.exec(text);
  if (ratio) return reduced(BigInt(ratio[1]!), BigInt(ratio[2]!));
  const decimal = /^([+-]?)(\d{1,4933})(?:\.(\d{1,4933}))?(?:[eE]([+-]?\d{1,3}))?$/u.exec(text);
  if (!decimal) throw new Error('domain');
  const [,sign,whole,tail = '',exponent = '0'] = decimal;
  const shift = Number(exponent) - tail.length;
  if (whole!.length + tail.length > 4933 || Math.abs(shift) > 4932) throw new Error('limit');
  const n = BigInt(sign + whole! + tail);
  return shift < 0 ? reduced(n,10n ** BigInt(-shift)) : reduced(n * 10n ** BigInt(shift),1n);
}
export function render(q: Fraction): string { return q[1] === 1n ? q[0].toString() : q.join('/'); }
export function order(a: Fraction,b: Fraction) { const d = a[0]*b[1]-b[0]*a[1]; return d < 0n ? -1 : d > 0n ? 1 : 0; }
export function plus(a: Fraction,b: Fraction) { return reduced(a[0]*b[1]+b[0]*a[1],a[1]*b[1]); }
export function minus(a: Fraction,b: Fraction) { return reduced(a[0]*b[1]-b[0]*a[1],a[1]*b[1]); }
export function times(a: Fraction,b: Fraction) { return reduced(a[0]*b[0],a[1]*b[1]); }
export function divide(a: Fraction,b: Fraction) { return reduced(a[0]*b[1],a[1]*b[0]); }
function power(a: Fraction, n: bigint) {
  if (n < 0n) return powerPositive(divide([1n,1n],a),-n);
  return powerPositive(a,n);
}
function powerPositive(a: Fraction,n: bigint): Fraction {
  if (n > 64n || n * BigInt(Math.max(a[0].toString(2).length,a[1].toString(2).length)) > BigInt(bitLimit)) throw new Error('limit');
  return reduced(a[0]**n,a[1]**n);
}
function hull(values: Fraction[]): Range {
  values.sort(order); return [values[0]!,values[values.length-1]!];
}
export function intervalOp(a:Range, op:string, b:Range):Range|undefined {
  if (op==='+') return [plus(a[0],b[0]),plus(a[1],b[1])];
  if (op==='-') return [minus(a[0],b[1]),minus(a[1],b[0])];
  if (op==='*') return hull(a.flatMap(x=>b.map(y=>times(x,y))));
  if (op==='/') {
    if (order(b[0],zero)<=0 && order(b[1],zero)>=0) throw new Error('uncertain_domain');
    return hull(a.flatMap(x=>b.map(y=>divide(x,y))));
  }
  if (op==='^' && !order(b[0],b[1]) && b[0][1]===1n && b[0][0]>=-64n && b[0][0]<=64n) {
    const n=b[0][0], crosses=order(a[0],zero)<=0 && order(a[1],zero)>=0;
    if (crosses && n<=0n) throw new Error('uncertain_domain');
    const endpoints=[power(a[0],n),power(a[1],n)];
    if (crosses && n>0n && n%2n===0n) endpoints.push(zero);
    return hull(endpoints);
  }
  return undefined;
}
