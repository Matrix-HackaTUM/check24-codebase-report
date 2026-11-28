import { Component, ComponentType, ReactNode } from "react";

const RELOADED = "chunk-reloaded";

export function loadChunk<T, P>(
  load: () => Promise<T>,
  pick: (m: T) => ComponentType<P>,
): () => Promise<{ default: ComponentType<P> }> {
  return () =>
    load().then(
      (m) => {
        sessionStorage.removeItem(RELOADED);
        return { default: pick(m) };
      },
      (error) => {
        if (!sessionStorage.getItem(RELOADED)) {
          sessionStorage.setItem(RELOADED, "1");
          window.location.reload();
          return new Promise<never>(() => {});
        }
        throw error;
      },
    );
}

export class ChunkBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="page-loading">
        <p>This view could not load, most likely because the site was rebuilt while the page was open.</p>
        <button type="button" onClick={() => window.location.reload()}>
          Reload the page
        </button>
      </div>
    );
  }
}
