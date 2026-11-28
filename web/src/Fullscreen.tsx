import { useCallback, useEffect, useRef, useState } from "react";

const NATIVE_WAIT_MS = 600;

export function useFullscreen<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [native, setNative] = useState(false);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    const sync = () => {
      const on = document.fullscreenElement !== null && document.fullscreenElement === ref.current;
      setNative(on);
      if (on) setExpanded(false);
    };
    document.addEventListener("fullscreenchange", sync);
    return () => document.removeEventListener("fullscreenchange", sync);
  }, []);

  useEffect(() => {
    if (!expanded) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setExpanded(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [expanded]);

  useEffect(() => {
    ref.current?.classList.toggle("expanded", expanded);
  }, [expanded]);

  const toggle = useCallback(() => {
    if (document.fullscreenElement) {
      void document.exitFullscreen();
      return;
    }
    if (expanded) {
      setExpanded(false);
      return;
    }
    const el = ref.current;
    if (!el) return;
    if (!document.fullscreenEnabled || !el.requestFullscreen) {
      setExpanded(true);
      return;
    }
    el.requestFullscreen().catch(() => setExpanded(true));
    window.setTimeout(() => {
      if (!document.fullscreenElement) setExpanded(true);
    }, NATIVE_WAIT_MS);
  }, [expanded]);

  return { ref, on: native || expanded, toggle };
}

export function FullscreenButton({ on, toggle }: { on: boolean; toggle: () => void }) {
  return (
    <button type="button" className="fullscreen-toggle" onClick={toggle} aria-pressed={on}>
      <svg viewBox="0 0 16 16" aria-hidden="true">
        {on ? (
          <path d="M6 2v4H2M10 2v4h4M6 14v-4H2M10 14v-4h4" />
        ) : (
          <path d="M2 6V2h4M14 6V2h-4M2 10v4h4M14 10v4h-4" />
        )}
      </svg>
      {on ? "Exit full screen" : "Full screen"}
    </button>
  );
}
