/** Measure a portable JSON tree before allocating its serialized representation.
 * Repeated references are charged at every occurrence, just as they are in a file. */
export function boundedJsonBytes(value: unknown, limit: number): number {
  let used = 0;
  const parents = new Set<object>();
  function charge(bytes: number) {
    used += bytes;
    if (used > limit) throw new Error('resource_budget');
  }
  function string(s: string) {
    charge(2);
    for (let i = 0; i < s.length; i++) {
      const n = s.charCodeAt(i);
      if (n === 34 || n === 92) charge(2);
      else if (n < 32) charge([8, 9, 10, 12, 13].includes(n) ? 2 : 6);
      else if (n < 0x80) charge(1);
      else if (n < 0x800) charge(2);
      else if (n >= 0xd800 && n <= 0xdfff) {
        const next = s.charCodeAt(i + 1);
        if (n <= 0xdbff && next >= 0xdc00 && next <= 0xdfff) { charge(4); i++; }
        else charge(6);
      } else charge(3);
    }
  }
  function visit(item: unknown) {
    if (typeof item === 'string') return string(item);
    if (item === undefined || item === null) return charge(4);
    if (typeof item === 'number' || typeof item === 'boolean') return charge(JSON.stringify(item).length);
    if (typeof item !== 'object' || parents.has(item) || parents.size >= 64) throw new Error('resource_budget');
    parents.add(item);
    charge(2);
    if (Array.isArray(item)) {
      for (let i = 0; i < item.length; i++) { if (i) charge(1); visit(item[i]); }
    } else {
      const record = item as Record<string, unknown>;
      let first = true;
      for (const key in record) {
        if (!Object.hasOwn(record, key) || record[key] === undefined) continue;
        charge(first ? 1 : 2); first = false;
        string(key); visit(record[key]);
      }
    }
    parents.delete(item);
  }
  visit(value);
  return used;
}
