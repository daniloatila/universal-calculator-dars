import { hasNativeUpdater, installerActive, notifyUpdateListeners, refreshLocalStatus, updateAction, updaterUnavailable } from './update-policy.ts';
import { UpdateSchedule, updateTiming } from './update-schedule.ts';

let authorized = false;
let schedule: UpdateSchedule | undefined;
export const checkingNativeUpdate = () => schedule?.checking ?? false;
export const changingNativeUpdateMode = () => schedule?.changingMode ?? false;
export const nativeNetworkAvailable = () => schedule?.networkPermit !== undefined;

export function startNativeUpdates() {
  if (!hasNativeUpdater() || schedule) return;
  void refreshLocalStatus();
  const controller = new UpdateSchedule({
    now: () => window.performance.now(),
    later(task,delay) {
      const id=window.setTimeout(task,delay);
      return () => window.clearTimeout(id);
    },
    async mode(offline) {
      if (updaterUnavailable()) return null;
      const reply = await updateAction('setMode',offline);
      if (updaterUnavailable()) return null;
      return offline && reply ? 'offline' : reply?.permit;
    },
    async check(permit) {
      const result = await updateAction('check',false,permit);
      // The local floor survives a failed transfer. A blocked snapshot alone
      // does not say whether the remote check succeeded.
      if (!result || result.state === 'temporaryFailure') return 'failure';
      if (result.reason === 'notPublished' && !result.blocked) return 'success';
      // The signed journal may still require confirmation of an older
      // installation after a successful remote check.
      if (result.reason === 'installNotConfirmed' &&
          (result.state === 'mandatory' || result.state === 'recovery')) return 'success';
      return result.reason === null ? 'success' : 'failure';
    },
    busy: installerActive,
    changed: notifyUpdateListeners,
  });
  schedule = controller;
  // A WebView reload creates a new document but can retain the native process
  // and its active download. Revoke the preceding document's permission first.
  void controller.setOnline(false);
  const connectivity = () => { void controller.setOnline(authorized && navigator.onLine); };
  const resume = () => {
    if (document.visibilityState === 'hidden') return;
    void refreshLocalStatus();
    connectivity();
    controller.wake(true);
  };
  window.addEventListener('online',connectivity);
  window.addEventListener('offline',connectivity);
  window.addEventListener('focus',resume);
  window.addEventListener('pageshow',resume);
  document.addEventListener('visibilitychange',resume);
  // Other instances share the authenticated journal. Reading it is local in
  // either network mode, including when there is no panel or active transfer.
  window.setInterval(() => { void refreshLocalStatus(); },updateTiming.localStatus);
}

export function authorizeNativeNetwork(value: boolean) {
  authorized = value;
  return schedule?.setOnline(authorized && navigator.onLine);
}
export const checkNativeUpdate = () => schedule?.check();
export const cancelNativeUpdate = () => updateAction('cancel', !nativeNetworkAvailable());
export function installNativeUpdate() {
  const permit = schedule?.networkPermit;
  return updateAction('install',permit === undefined,permit);
}
