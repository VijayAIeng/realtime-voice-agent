"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { Stats } from "@/lib/types";

const STEPS = [
  ["Microphone", "Next.js records your voice and sends a small piece every 32 ms over a WebSocket."],
  ["Voice detection", "Silero VAD scores each piece to find when you start and stop."],
  ["Speech to text", "Words are written while you are still talking."],
  ["Early guess", "After a very short pause, FastAPI starts a hidden answer and cancels it if you continue."],
  ["Responder", "A quick skill, the cache, or the local language model writes the answer."],
  ["Sentence cutter", "The answer is cut into short pieces as it arrives."],
  ["Text to speech", "Each piece becomes sound and is streamed back to the browser."],
  ["Memory", "Chats and facts are saved in SQLite on this computer."],
];

export default function PipelinePage() {

  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    const load = () => api<Stats>("stats").then(setStats).catch(() => setStats(null));

    void load();
    const timer = setInterval(load, 3000);

    return () => clearInterval(timer);
  }, []);

  return (
    <main className="mx-auto w-full max-w-3xl p-4">
      <h1 className="text-2xl font-bold">How a voice turn travels</h1>
      <ol className="mt-4">
        {STEPS.map(([name, text], index) => (
          <li key={name} className="mb-2 flex gap-4 rounded-2xl border border-line bg-surface p-4">
            <span className="text-2xl font-bold text-accent tabular-nums">{index + 1}</span>
            <div>
              <h2 className="font-semibold">{name}</h2>
              <p className="text-muted">{text}</p>
            </div>
          </li>
        ))}
      </ol>

      <h2 className="mt-6 text-lg font-semibold">Measured speed since the server started</h2>
      <table className="mt-2 w-full text-left tabular-nums">
        <thead className="text-sm text-muted">
          <tr><th>Kind</th><th>Replies</th><th>Typical (p50)</th><th>Slow end (p95)</th></tr>
        </thead>
        <tbody>
          {(["voice", "text"] as const).map((kind) => (
            <tr key={kind} className="border-t border-line">
              <td className="py-2 capitalize">{kind}</td>
              <td>{stats?.latency[kind].count ?? 0}</td>
              <td>{stats?.latency[kind].count ? `${stats.latency[kind].p50} ms` : "none yet"}</td>
              <td>{stats?.latency[kind].count ? `${stats.latency[kind].p95} ms` : "none yet"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-3 text-muted">
        Answer cache: {stats?.response_cache.hits ?? 0} reused. Voice cache: {stats?.audio_cache?.hits ?? 0} reused.
      </p>
    </main>
  );
}
