export const updateTiming = {
  regular: 4 * 60 * 60_000,
  resume: 15 * 60_000,
  minimum: 60_000,
  maximumRetry: 60 * 60_000,
  localStatus: 20_000,
} as const;

type CheckResult = 'success' | 'failure';
interface ScheduleHost {
  now(): number;
  later(task: () => void, delay: number): () => void;
  mode(offline: boolean): Promise<number | 'offline' | null | undefined>;
  check(permit: number): Promise<CheckResult>;
  busy(): boolean;
  changed(): void;
}

/** Session-scoped permission. The native process starts offline and owns the revocable permit. */
export class UpdateSchedule {
  private online?: boolean;
  private revokeRequired = false;
  private transitioning = false;
  private generation = 0;
  private changes = Promise.resolve();
  private permit?: number;
  private active?: Promise<void>;
  private stopTimer?: () => void;
  private last = -Infinity;
  private retryAt = 0;
  private failures = 0;
  private host: ScheduleHost;

  constructor(host: ScheduleHost) { this.host = host; }
  get checking() { return this.active !== undefined; }
  get changingMode() { return this.transitioning; }
  get networkPermit() { return this.online ? this.permit : undefined; }

  setOnline(value: boolean) {
    if (value === this.online) return this.changes;
    this.online = value;
    this.transitioning = true;
    if (!value) this.revokeRequired = true;
    const generation = ++this.generation;
    this.permit = undefined;
    this.active = undefined;
    this.stopTimer?.();
    this.host.changed();
    return this.applyMode(value, generation);
  }

  private applyMode(value: boolean, generation: number) {
    // Every revocation reaches the native process, even if the user re-enables
    // networking before it acknowledges the preceding transition.
    this.changes = this.changes.then(async () => {
      if (value && generation !== this.generation) return;
      if (!value || this.revokeRequired) {
        const ack = await this.host.mode(true);
        this.revokeRequired = ack !== 'offline' && ack !== null;
        if (generation !== this.generation) return;
        if (this.revokeRequired) { this.retryMode(value,generation); return; }
      }
      const permit = value ? await this.host.mode(false) : null;
      if (generation !== this.generation) return;
      if (permit === undefined) { this.retryMode(value,generation); return; }
      this.permit = typeof permit === 'number' ? permit : undefined;
      this.transitioning = false;
      this.host.changed();
      this.wake(false);
    });
    return this.changes;
  }

  private retryMode(value: boolean, generation: number) {
    this.stopTimer = this.host.later(() => {
      if (generation === this.generation) void this.applyMode(value,generation);
    }, this.retryDelay());
  }

  private retryDelay() {
    this.failures++;
    return Math.min(updateTiming.maximumRetry,updateTiming.minimum * 2 ** Math.min(this.failures-1,6));
  }

  private schedule(time: number) {
    this.stopTimer?.();
    const generation = this.generation;
    this.stopTimer = this.host.later(() => {
      if (generation !== this.generation) return;
      // Timers can fire just before a fractional deadline. Preserve the
      // remaining delay without allowing an early request or losing the loop.
      if (this.host.now() < time) this.schedule(time);
      else void this.check();
    }, Math.max(1,Math.ceil(time-this.host.now())));
  }

  wake(resumed: boolean) {
    if (this.permit === undefined || this.active) return;
    const due = Math.max(this.retryAt, this.last + (resumed ? updateTiming.resume : updateTiming.minimum));
    if (this.host.now() >= due) void this.check();
    else if (!resumed) this.schedule(due);
  }

  check(): Promise<void> {
    const permit = this.networkPermit;
    if (permit === undefined) return Promise.resolve();
    if (this.active) return this.active;
    const now = this.host.now();
    const due = Math.max(this.retryAt, this.last + updateTiming.minimum);
    if (now < due) return Promise.resolve();
    if (this.host.busy()) { this.schedule(now + updateTiming.minimum); return Promise.resolve(); }
    this.stopTimer?.();
    this.last = now;
    const generation = this.generation;
    const attempt = async () => {
      let result: CheckResult = 'failure';
      try {
        if (generation !== this.generation) return;
        result = await this.host.check(permit);
      } finally {
        if (generation === this.generation) {
          this.active = undefined;
          if (result === 'success') this.failures = 0;
          const delay = result === 'failure' ? this.retryDelay() : updateTiming.regular;
          this.retryAt = result === 'failure' ? this.host.now() + delay : 0;
          this.schedule(this.host.now() + delay);
          this.host.changed();
        }
      }
    };
    this.active = Promise.resolve().then(attempt);
    this.host.changed();
    return this.active;
  }
}
