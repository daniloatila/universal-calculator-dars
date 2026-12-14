/** Decode a size-checked import before parsing it. Never repair corrupt bytes in user data. */
export async function readUtf8(file: Blob): Promise<string> {
  const bytes = await file.arrayBuffer();
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  } catch {
    throw new Error('invalid_input');
  }
}
