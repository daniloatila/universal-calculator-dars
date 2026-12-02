const states = ['initializing','checking','current','available','mandatory','downloading','verifying','installing','restarting','recovery','temporaryFailure','offline','incompatible','blocked'] as const;
export type UpdateState = typeof states[number];
export type UpdateAction = 'status' | 'check' | 'install' | 'cancel';
export interface UpdateStatus {
  state: UpdateState;
  blocked: boolean;
  installed: string;
  version: string | null;
  reason: string | null;
}

type Bridge = { invoke(command: string, args: object): Promise<unknown> };
function nativeBridge(): Bridge | undefined {
  if (typeof window === 'undefined') return;
  const { origin, protocol, hostname, port } = window.location;
  if (origin !== 'http://tauri.localhost' && origin !== 'https://tauri.localhost' &&
      !(protocol === 'tauri:' && hostname === 'localhost' && !port)) return;
  return (window as Window & { __TAURI_INTERNALS__?: Bridge }).__TAURI_INTERNALS__;
}
export const hasNativeUpdater = () => Boolean(nativeBridge()?.invoke);
const initial: UpdateStatus = { state:'initializing', blocked:false, installed:'', version:null, reason:null };
let current = initial;
const listeners = new Set<() => void>();
const activeGroups = new WeakSet<AbortSignal>();
let operations = 0;
let installing = false;
let awaitingInstaller = false;
let serial = 0;
export const getUpdateStatus = () => current;
export const subscribeUpdates = (listener: () => void) => { listeners.add(listener); return () => { listeners.delete(listener); }; };
const notify = () => { for (const fn of listeners) fn(); };
export const calculationsActive = () => operations !== 0;
export const installerNeedsStatus = () => awaitingInstaller;

function isReply(value: unknown): value is UpdateStatus {
  if (!value || typeof value !== 'object') return false;
  const r = value as Record<string, unknown>;
  return states.includes(r.state as UpdateState) && typeof r.blocked === 'boolean' && typeof r.installed === 'string' &&
    (r.version === null || typeof r.version === 'string') && (r.reason === null || typeof r.reason === 'string');
}

export async function updateAction(action: UpdateAction, offline: boolean) {
  const bridge = nativeBridge();
  if (!bridge || (action === 'install' && (operations > 0 || installing))) return;
  const ticket = action === 'status' ? serial : ++serial;
  if (action === 'install') installing = true;
  try {
    const reply = await bridge.invoke('dars_update', { action, offline });
    if (!isReply(reply)) throw new Error('Invalid updater response');
    if (ticket === serial) {
      current = { ...reply };
      if (reply.state === 'installing' || reply.state === 'restarting') awaitingInstaller = true;
      if (reply.state === 'current' || reply.state === 'recovery') awaitingInstaller = false;
      if (action !== 'status') serial++;
    }
  } catch {
    if (ticket === serial) current = { ...current, state: 'temporaryFailure', reason: null };
  } finally {
    if (action === 'install') installing = false;
    notify();
  }
}

export function enterCalculation(signal?: AbortSignal, group = false): (() => void) | undefined {
  if (!hasNativeUpdater()) return () => {};
  if ((!signal || !activeGroups.has(signal)) && (current.blocked || current.state === 'initializing' || installing || awaitingInstaller)) return;
  operations++;
  if (group && signal) activeGroups.add(signal);
  if (operations === 1) notify();
  return () => {
    if (group && signal) activeGroups.delete(signal);
    if (--operations === 0) notify();
  };
}
