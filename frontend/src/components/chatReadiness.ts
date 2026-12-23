const STARTUP_TIMEOUT_MS = 6 * 60_000;
const HEALTH_CHECK_TIMEOUT_MS = 60_000;
const HEALTH_CACHE_MS = 15_000;

export class ChatReadiness {
  private url: string;
  private currentCheck?: Promise<boolean>;
  private readyUntil = 0;
  private request?: AbortController;
  private cancelPause?: () => void;

  constructor(url: string) {
    this.url = url;
  }

  async checkHealth(timeoutMs = HEALTH_CHECK_TIMEOUT_MS): Promise<boolean> {
    if (Date.now() < this.readyUntil) return true;
    if (this.currentCheck) return this.currentCheck;

    this.currentCheck = this.fetchHealth(timeoutMs);
    const ready = await this.currentCheck;
    this.currentCheck = undefined;
    if (ready) this.readyUntil = Date.now() + HEALTH_CACHE_MS;
    return ready;
  }

  async waitUntilReady(signal: AbortSignal): Promise<boolean> {
    const deadline = Date.now() + STARTUP_TIMEOUT_MS;
    let delay = 1000;

    while (!signal.aborted && Date.now() < deadline) {
      const remaining = deadline - Date.now();
      const ready = await this.checkHealth(Math.min(HEALTH_CHECK_TIMEOUT_MS, remaining));
      if (ready) return true;
      if (signal.aborted || Date.now() >= deadline) return false;

      await this.pause(Math.min(delay, deadline - Date.now()));
      delay = Math.min(delay * 2, 10_000);
    }
    return false;
  }

  cancel() {
    this.request?.abort();
    this.cancelPause?.();
  }

  private async fetchHealth(timeoutMs: number): Promise<boolean> {
    const request = new AbortController();
    this.request = request;
    const timer = window.setTimeout(() => request.abort(), timeoutMs);
    try {
      const response = await fetch(`${this.url}/health`, {
        cache: 'no-store',
        signal: request.signal,
      });
      return response.ok;
    } catch {
      return false;
    } finally {
      window.clearTimeout(timer);
      this.request = undefined;
    }
  }

  private async pause(ms: number) {
    await new Promise<void>((resolve) => {
      const timer = window.setTimeout(resolve, ms);
      this.cancelPause = () => {
        window.clearTimeout(timer);
        resolve();
      };
    });
    this.cancelPause = undefined;
  }
}
