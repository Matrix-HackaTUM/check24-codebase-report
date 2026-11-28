import { href } from "./App";

export const PRODUCT = "Team Matrix";

export function BrandMark({ size = 22 }: { size?: number }) {
  return (
    <svg className="brand-mark" viewBox="0 0 32 32" width={size} height={size} aria-hidden="true">
      <rect width="32" height="32" rx="7" fill="#1e2b32" />
      <path d="M10 9.5h9a3.5 3.5 0 0 1 3.5 3.5v3" fill="none" stroke="#9d8cf0" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M22 22.5h-9A3.5 3.5 0 0 1 9.5 19v-3" fill="none" stroke="#9d8cf0" strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="9.5" cy="9.5" r="3.6" fill="#e2b13c" />
      <circle cx="22.5" cy="22.5" r="3.6" fill="#c23b22" />
    </svg>
  );
}

export function BrandBar() {
  return (
    <div className="brand-bar">
      <a className="brand" href={href({ page: "overview" })}>
        <BrandMark />
        <span>{PRODUCT}</span>
      </a>
      <span className="brand-note">Codebase reports for three open-source repositories</span>
    </div>
  );
}
