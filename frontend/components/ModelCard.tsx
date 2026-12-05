"use client";

import { useState } from "react";

import { api } from "@/lib/api";
import type { ModelRow, TestResult } from "@/lib/types";

const ROLE_NAMES = {
  vad: "Voice detection",
  asr: "Speech to text",
  llm: "Language model",
  tts: "Text to speech",
};

function statusText(model: ModelRow) {

  if (!model.active) {
    return model.downloaded ? "Optional, downloaded" : "Optional";
  }

  if (model.state === "downloading") {
    return `Downloading ${model.percent}%`;
  }

  if (model.state === "ready") {
    return `Ready, loaded in ${model.load_ms} ms`;
  }

  return model.state === "error" ? "Error" : model.state === "loading" ? "Loading" : "Waiting";
}

export function ModelCard({ model, ready }: { model: ModelRow; ready: boolean }) {

  const [result, setResult] = useState("");
  const [busy, setBusy] = useState(false);

  const test = async () => {
    setBusy(true);

    try {
      const data = await api<TestResult>(`models/${model.role}/test`, "POST");
      const first = data.first_word_ms ? `, first word ${data.first_word_ms} ms` : "";
      setResult(`${data.output} (total ${data.total_ms} ms${first})`);
    } catch (error) {
      setResult((error as Error).message);
    }

    setBusy(false);
  };

  return (
    <article className={`flex flex-col rounded-2xl border bg-surface p-4 ${model.active ? "border-accent" : "border-line"}`}>
      <p className="text-sm text-muted">{ROLE_NAMES[model.role]}</p>
      <h2 className="text-lg font-semibold">{model.name}</h2>
      <p className={`text-sm ${model.state === "ready" ? "text-accent" : "text-warm"}`}>{statusText(model)}</p>
      {model.state === "downloading" && (
        <progress className="w-full" max={100} value={model.percent} aria-label={`Downloading ${model.name}`} />
      )}
      {model.error && <p className="text-sm break-words text-warm">{model.error}</p>}
      <p className="mt-3"><strong>What it does: </strong>{model.job}</p>
      <p className="mt-1"><strong>Why this one: </strong>{model.why}</p>
      <p className="mt-3 text-sm text-muted">About {model.size_mb} MB. Licence: {model.licence}.</p>
      <a className="text-sm break-all text-violet underline" href={model.source} rel="noreferrer" target="_blank">Download source</a>
      {model.active && (
        <div className="mt-auto pt-3">
          <button type="button" className="button text-sm" disabled={!ready || busy} onClick={test}>
            {busy ? "Testing" : "Run a live test"}
          </button>
          <p className="mt-2 text-sm break-words" role="status">{result}</p>
        </div>
      )}
    </article>
  );
}
