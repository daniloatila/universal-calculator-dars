const states = ['initializing','checking','current','available','mandatory','downloading','verifying','installing','restarting','recovery','temporaryFailure','offline','incompatible','blocked'] as const;
export type UpdateState = typeof states[number];
export type UpdateAction = 'status' | 'check' | 'install' | 'cancel' | 'setMode';
export interface UpdateStatus {
  state: UpdateState;
  blocked: boolean;
  installed: string;
  version: string | null;
  reason: string | null;
  permit?: number;
  epoch?: string;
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
let statusRead: Promise<UpdateStatus | undefined> | undefined;
export const getUpdateStatus = () => current;
export const subscribeUpdates = (listener: () => void) => { listeners.add(listener); return () => { listeners.delete(listener); }; };
export const notifyUpdateListeners = () => { for (const fn of listeners) fn(); };
export const calculationsActive = () => operations !== 0;
export const installerNeedsStatus = () => awaitingInstaller;
export const installerActive = () => installing || awaitingInstaller;

function isReply(value: unknown): value is UpdateStatus {
  if (!value || typeof value !== 'object') return false;
  const r = value as Record<string, unknown>;
  return states.includes(r.state as UpdateState) && typeof r.blocked === 'boolean' && typeof r.installed === 'string' &&
    (r.version === null || typeof r.version === 'string') && (r.reason === null || typeof r.reason === 'string') &&
    (r.epoch == null || (typeof r.epoch === 'string' && /^[1-9]\d{0,19}$/.test(r.epoch))) &&
    (r.permit == null || (typeof r.permit === 'number' && Number.isSafeInteger(r.permit) && r.permit >= 0));
}

export function refreshLocalStatus() {
  if (updaterUnavailable()) return Promise.resolve(current);
  statusRead ??= updateAction('status', true).finally(() => { statusRead = undefined; });
  return statusRead;
}

export const updaterUnavailable = () => current.state === 'incompatible' &&
  (current.reason === 'externalPackage' || current.reason === 'trustUnavailable');

export async function updateAction(action: UpdateAction, offline: boolean, permit?: number) {
  const bridge = nativeBridge();
  if (!bridge || (action === 'install' && (operations > 0 || installing))) return;
  const ticket = action === 'status' ? serial : ++serial;
  if (action === 'install') installing = true;
  try {
    const args = permit === undefined ? { action, offline } : { action, offline, permit };
    const reply = await bridge.invoke('dars_update', args);
    if (!isReply(reply)) throw new Error('Invalid updater response');
    if (ticket === serial) {
      // An older process or a local read finishing after a newer check cannot
      // lift a verified minimum version within this installation.
      if (current.installed === reply.installed) {
        const oldEpoch = BigInt(current.epoch ?? 0), newEpoch = BigInt(reply.epoch ?? 0);
        if (newEpoch && newEpoch < oldEpoch) return;
        if (current.blocked && !reply.blocked && newEpoch <= oldEpoch) return;
      }
      // A background poll with an unchanged journal must not erase the check
      // result before the user can see it. A real lock or recovery always wins.
      const unchanged = action === 'status' && reply.state === 'current' && !reply.reason &&
        current.installed === reply.installed && current.version === reply.version &&
        (current.state === 'temporaryFailure' || current.reason === 'notPublished');
      if (!unchanged) current = { ...reply };
      if (reply.state === 'installing' || reply.state === 'restarting') awaitingInstaller = true;
      if (reply.state === 'current' || reply.state === 'recovery') awaitingInstaller = false;
      if (action !== 'status') serial++;
      return reply;
    }
  } catch {
    if (ticket === serial) current = { ...current, state: 'temporaryFailure', reason: null };
  } finally {
    if (action === 'install') installing = false;
    notifyUpdateListeners();
  }
}

export function enterCalculation(signal?: AbortSignal, group = false): (() => void) | undefined {
  if (!hasNativeUpdater()) return () => {};
  if ((!signal || !activeGroups.has(signal)) && (current.blocked || current.state === 'initializing' || installing || awaitingInstaller)) return;
  operations++;
  if (group && signal) activeGroups.add(signal);
  if (operations === 1) notifyUpdateListeners();
  return () => {
    if (group && signal) activeGroups.delete(signal);
    if (--operations === 0) notifyUpdateListeners();
  };
}
