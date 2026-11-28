import { useEffect, useState } from "react";
import { IndexEntry, loadIndex } from "./data";
import { PRODUCT } from "./Brand";
import { Triage } from "./home/Triage";

export function Overview() {
  const [repos, setRepos] = useState<IndexEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    document.title = `Where to start fixing — ${PRODUCT}`;
    loadIndex().then(setRepos, (e: Error) => setError(e.message));
  }, []);

  if (error) {
    return (
      <main className="triage">
        <p className="error">{error}</p>
      </main>
    );
  }
  if (!repos) {
    return (
      <main className="triage">
        <p className="muted">Loading repositories…</p>
      </main>
    );
  }
  return <Triage repos={repos} />;
}
