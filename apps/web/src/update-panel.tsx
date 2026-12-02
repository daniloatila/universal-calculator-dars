import { useEffect, useState, useSyncExternalStore } from 'react';
import type { Messages } from './i18n';
import { checkWebUpdate, readWebUpdate, subscribeWebUpdate } from './offline';
import type { AssetMode } from './offline';
import { calculationsActive, getUpdateStatus, hasNativeUpdater, installerNeedsStatus, subscribeUpdates, updateAction } from './update-policy';
import { version } from '../package.json';

export default function UpdatePanel({ messages, expanded, mode, nativeOffline }: {
  messages: Messages; expanded: boolean; mode: AssetMode; nativeOffline: boolean;
}) {
  const t = messages.update;
  const web = useSyncExternalStore(subscribeWebUpdate, readWebUpdate);
  const native = useSyncExternalStore(subscribeUpdates, getUpdateStatus);
  const busy = useSyncExternalStore(subscribeUpdates, calculationsActive);
  const installing = useSyncExternalStore(subscribeUpdates, installerNeedsStatus);
  const [pending, setPending] = useState<'check'|'install'>();
  const [saved, setSaved] = useState(false);
  const desktop = hasNativeUpdater();
  const offline = desktop ? nativeOffline : mode !== 'online';
  const visible = expanded || (desktop ? native.blocked : web === 'available');
  const state = desktop ? native.state : web;
  useEffect(() => { setSaved(false); }, [native.version]);
  useEffect(() => {
    if ((!pending && !installing) || !desktop) return;
    const timer = window.setInterval(() => { void updateAction('status', offline); }, 1200);
    return () => window.clearInterval(timer);
  }, [pending, installing, desktop, offline]);
  if (!visible || (!desktop && mode === 'packaged')) return null;
  async function perform(action: 'check'|'install') {
    if (pending || (action === 'install' && (!saved || busy))) return;
    setPending(action);
    try {
      if (desktop) await updateAction(action, offline);
      else await checkWebUpdate();
    } finally { setPending(undefined); }
  }
  const canInstall = desktop && Boolean(native.version) &&
    (native.blocked || native.state === 'available' || native.state === 'recovery') && !installing &&
    !['downloading','verifying','installing','restarting'].includes(native.state);
  return <section className="operations update-panel" aria-label={t.title} data-testid="update-panel">
    <h2>{t.title}</h2>
    <p role="status"><bdi>{native.installed || version}</bdi> · {t[state]} {native.version && <bdi>{native.version}</bdi>}</p>
    {desktop && native.reason === 'trustUnavailable' && <p>{t.trustUnavailable}</p>}
    {desktop && native.blocked && <p>{t.blockedHelp}</p>}
    {desktop && !native.blocked && <p>{t.network}</p>}
    {!desktop && web === 'available' && <p>{t.webReady}</p>}
    {offline && <p>{t.offlineHelp}</p>}
    <div className="privacy-actions">
      <button type="button" className="quiet-action" disabled={offline || installing || Boolean(pending) || state === 'checking'} onClick={() => void perform('check')}>{t.check}</button>
      {pending === 'check' && desktop && <button type="button" className="quiet-action" onClick={() => void updateAction('cancel', offline)}>{t.cancel}</button>}
    </div>
    {canInstall && <div>
      {!native.blocked && <p>{t.blockedHelp}</p>}
      <label><input type="checkbox" checked={saved} onChange={event => setSaved(event.target.checked)}/>{t.saved}</label>
      {busy && <p>{t.busy}</p>}
      <button type="button" className="quiet-action" disabled={!saved || busy || Boolean(pending)} onClick={() => void perform('install')}>{t.install}</button>
    </div>}
  </section>;
}
