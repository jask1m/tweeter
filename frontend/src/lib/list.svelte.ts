import { read } from "./api";

export class RemoteList<T> {
  items = $state.raw<T[]>([]);
  loading = $state(true);
  error = $state.raw<unknown>(null);
  private request?: AbortController;

  constructor(private path: () => string) {}

  cancel() {
    this.request?.abort();
  }

  refresh = async () => {
    this.cancel();
    const request = new AbortController();
    this.request = request;
    this.loading = true;
    this.error = null;
    try {
      const items = await read<T[]>(this.path(), request.signal);
      if (!request.signal.aborted) this.items = items;
    } catch (cause) {
      if (!request.signal.aborted) this.error = cause;
    } finally {
      if (!request.signal.aborted) this.loading = false;
    }
  };
}
