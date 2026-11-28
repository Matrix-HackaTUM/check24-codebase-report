import type { ReactNode } from "react";
import { Finding } from "./data";

type IconProps = { className?: string; title?: string };

function Svg({ children, className, title }: IconProps & { children: ReactNode }) {
  return (
    <svg
      className={`icon ${className ?? ""}`}
      viewBox="0 0 16 16"
      width="1em"
      height="1em"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      role={title ? "img" : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title}
    >
      {children}
    </svg>
  );
}

const PATHS: Record<Finding["type"], ReactNode> = {
  "module-cycle": (
    <>
      <rect x="1.5" y="1.5" width="5" height="5" rx="1" />
      <rect x="9.5" y="9.5" width="5" height="5" rx="1" />
      <path d="M9 3.5h3.5a1 1 0 0 1 1 1V7" />
      <path d="M12 5.8 13.5 7.5 15 5.8" />
      <path d="M7 12.5H3.5a1 1 0 0 1-1-1V9" />
      <path d="M4 10.2 2.5 8.5 1 10.2" />
    </>
  ),
  "class-cycle": (
    <>
      <path d="M13 8a5 5 0 1 1-1.6-3.7" />
      <path d="M11.8 1.6 11.6 4.6 14.6 4.4" />
      <circle cx="8" cy="8" r="1.4" fill="currentColor" stroke="none" />
    </>
  ),
  "god-class": (
    <>
      <circle cx="8" cy="8" r="2.6" />
      <circle cx="2.5" cy="2.5" r="1.2" />
      <circle cx="13.5" cy="2.5" r="1.2" />
      <circle cx="2.5" cy="13.5" r="1.2" />
      <circle cx="13.5" cy="13.5" r="1.2" />
      <path d="M3.4 3.4 6.1 6.1M12.6 3.4 9.9 6.1M3.4 12.6 6.1 9.9M12.6 12.6 9.9 9.9" />
    </>
  ),
  hotspot: (
    <path d="M8 14.5c-2.8 0-4.5-1.9-4.5-4.3 0-2.6 2.2-3.6 2.6-6.7 1.9 1.1 2.4 3 2.2 4.4 1-.4 1.5-1.3 1.6-2.4 1.6 1.4 2.6 3 2.6 4.7 0 2.4-1.7 4.3-4.5 4.3Z" />
  ),
  "endpoint-auth": (
    <>
      <path d="M8 1.5 2.5 3.5v4c0 3.3 2.3 5.9 5.5 7 3.2-1.1 5.5-3.7 5.5-7v-4L8 1.5Z" />
      <path d="M8 6v3" />
      <circle cx="8" cy="11.2" r=".4" />
    </>
  ),
  duplication: (
    <>
      <rect x="1.5" y="1.5" width="8.5" height="10" rx="1" />
      <path d="M6 14.5h7.5a1 1 0 0 0 1-1V5" />
      <path d="M4 5h3.5M4 8h3.5" />
    </>
  ),
  "layer-violation": (
    <>
      <path d="M1.5 4h8M1.5 8h6M1.5 12h8" />
      <path d="M11 13.5 14 3.5" />
      <path d="M11.6 5 14 3.5 15 6.1" />
    </>
  ),
};

const TITLES: Record<Finding["type"], string> = {
  "module-cycle": "Module cycle",
  "class-cycle": "Class cycle",
  "god-class": "God class",
  hotspot: "Hotspot",
  "layer-violation": "Layer violation",
  duplication: "Duplication",
  "endpoint-auth": "Endpoint authorization",
};

export function TypeIcon({ type, className }: { type: Finding["type"]; className?: string }) {
  return (
    <Svg className={`type-icon ${className ?? ""}`} title={TITLES[type]}>
      {PATHS[type]}
    </Svg>
  );
}

export function ExternalIcon({ className }: IconProps) {
  return (
    <Svg className={`external-icon ${className ?? ""}`}>
      <path d="M9.5 2.5h4v4" />
      <path d="M13.5 2.5 7.5 8.5" />
      <path d="M12 9.5v3a1 1 0 0 1-1 1H3.5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h3" />
    </Svg>
  );
}
