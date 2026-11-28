export type Checks = {
  citations?: number;
  dropped?: number;
  numbersChecked?: number;
  badNumbers?: string[];
  namesChecked?: number;
  badNames?: string[];
};

function count(n: number, one: string): string {
  return `${n} ${n === 1 ? one : `${one}s`}`;
}

export function LlmTag() {
  return (
    <span className="llm-tag" role="img" aria-label="Written by an LLM" title="Written by an LLM from the measured facts">
      <svg viewBox="0 0 16 16" aria-hidden="true">
        <path d="M7 1.5c.4 2.9 1.6 4.1 4.5 4.5-2.9.4-4.1 1.6-4.5 4.5-.4-2.9-1.6-4.1-4.5-4.5 2.9-.4 4.1-1.6 4.5-4.5Z" />
        <path d="M12.5 9.5c.2 1.4.8 2 2.2 2.2-1.4.2-2 .8-2.2 2.2-.2-1.4-.8-2-2.2-2.2 1.4-.2 2-.8 2.2-2.2Z" />
      </svg>
    </span>
  );
}

export function LlmChecks({ checks }: { checks: Checks }) {
  const badNumbers = checks.badNumbers ?? [];
  const badNames = checks.badNames ?? [];
  const verified = [
    checks.citations ? count(checks.citations, "citation") : "",
    (checks.numbersChecked ?? 0) - badNumbers.length > 0 ? count((checks.numbersChecked ?? 0) - badNumbers.length, "number") : "",
    (checks.namesChecked ?? 0) - badNames.length > 0 ? count((checks.namesChecked ?? 0) - badNames.length, "name") : "",
  ].filter(Boolean);
  const problems = [
    badNumbers.length ? `${count(badNumbers.length, "number")} not in the facts (${badNumbers.join(", ")})` : "",
    badNames.length ? `${count(badNames.length, "name")} not in the repository (${badNames.join(", ")})` : "",
    checks.dropped ? `${count(checks.dropped, "citation")} outside the shown code removed` : "",
  ].filter(Boolean);
  if (!verified.length && !problems.length) return null;
  return (
    <p className="llm-checks">
      {verified.length > 0 && <span>Verified: {verified.join(", ")}</span>}
      {problems.length > 0 && <span className="warn">{problems.join("; ")}</span>}
    </p>
  );
}
