import type { Metrics } from "@/lib/types";

const STAGES: [keyof Metrics, string][] = [
  ["endpoint_ms", "Waiting for you to finish"],
  ["asr_final_ms", "Speech to text"],
  ["llm_first_token_ms", "First word from model"],
  ["tts_first_ms", "First voice piece"],
  ["source", "Answered by"],
];

type Props = {
  metrics: Metrics | null;
  facts: Record<string, string>;
  onForget: () => void;
};

export function InsightsPanel({ metrics, facts, onForget }: Props) {

  const entries = Object.entries(facts);
  const slow = (metrics?.total_ms ?? 0) > 500;

  return (
    <aside className="overflow-y-auto bg-surface p-4">
      <h2 className="text-xs text-muted">Last reply speed</h2>
      <p className={`text-5xl font-bold tabular-nums ${slow ? "text-warm" : "text-accent"}`}>
        {metrics?.total_ms ?? 0}
        <small className="ml-1 text-base">ms</small>
      </p>
      <dl className="mt-2 grid grid-cols-[1fr_auto] gap-x-2 gap-y-1 text-sm">
        {metrics && STAGES.filter(([key]) => metrics[key] !== undefined).map(([key, label]) => (
          <div key={key} className="contents">
            <dt>{label}</dt>
            <dd className="tabular-nums">{metrics[key]}{key === "source" ? "" : " ms"}</dd>
          </div>
        ))}
      </dl>
      <h2 className="mt-5 mb-2 text-xs text-muted">Memory</h2>
      {entries.length === 0 && <p className="text-sm">Nothing saved yet. Try: my name is Alex.</p>}
      <ul className="text-sm">
        {entries.map(([key, value]) => (
          <li key={key} className="mb-1 break-words">{key.split(":")[0]}: {value}</li>
        ))}
      </ul>
      <button type="button" className="button mt-3 text-sm" onClick={onForget}>Forget about me</button>
    </aside>
  );
}
