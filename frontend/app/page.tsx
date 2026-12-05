"use client";

import { useEffect, useRef } from "react";

import { Composer } from "@/components/Composer";
import { HistoryPanel } from "@/components/HistoryPanel";
import { InsightsPanel } from "@/components/InsightsPanel";
import { useAssistant } from "@/hooks/useAssistant";
import type { BotState } from "@/lib/types";

const STATUS: Record<BotState, [string, string]> = {
  offline: ["Reconnecting", "var(--color-line)"],
  loading: ["Loading models", "var(--color-warm)"],
  idle: ["Ready", "var(--color-violet)"],
  listening: ["Listening", "var(--color-accent)"],
  thinking: ["Thinking", "var(--color-warm)"],
  speaking: ["Speaking", "var(--color-violet)"],
};

const BUBBLE = {
  user: "self-end bg-violet/30",
  assistant: "self-start bg-surface",
  notice: "self-start border border-line text-muted",
};

export default function AssistantPage() {

  const bot = useAssistant();
  const listRef = useRef<HTMLElement>(null);
  const [label, glow] = STATUS[bot.state];

  useEffect(() => {
    listRef.current?.scrollTo(0, listRef.current.scrollHeight);
  }, [bot.bubbles]);

  return (
    <div className="grid flex-1 grid-cols-1 lg:h-[calc(100dvh-49px)] lg:flex-none lg:grid-cols-[240px_minmax(0,1fr)_270px]">
      <div className="order-2 flex min-h-0 flex-col *:flex-1 lg:order-none">
        <HistoryPanel sessions={bot.sessions} onNew={bot.newChat} onOpen={bot.openSession} onDelete={bot.deleteSession} />
      </div>

      <main className="order-1 flex h-[calc(100dvh-49px)] min-h-0 flex-col p-4 lg:order-none lg:h-auto">
        <header className="flex items-center gap-5">
          <div ref={bot.orbRef} className="orb" data-state={bot.state} style={{ "--glow": glow } as React.CSSProperties} />
          <div>
            <p className="text-xl font-semibold" role="status">{label}</p>
            {bot.state === "loading" && <p className="text-sm text-muted">The first start downloads the models. See the Models page.</p>}
          </div>
        </header>

        <section ref={listRef} className="my-3 flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto" aria-live="polite">
          {bot.bubbles.map((bubble, index) => (
            <div key={index} className={`max-w-[80%] rounded-2xl px-4 py-2 break-words whitespace-pre-wrap ${BUBBLE[bubble.role]}`}>
              {bubble.text}
            </div>
          ))}
        </section>

        <p className="mb-2 min-h-6 text-accent">{bot.partial}</p>

        <Composer
          micOn={bot.micOn}
          wake={bot.wake}
          disabled={bot.state === "offline" || bot.state === "loading"}
          onMic={bot.toggleMic}
          onSend={bot.sendText}
          onStop={bot.stop}
          onWake={bot.changeWake}
        />
      </main>

      <div className="order-3 flex min-h-0 flex-col *:flex-1 lg:order-none">
        <InsightsPanel metrics={bot.metrics} facts={bot.facts} onForget={bot.forget} />
      </div>
    </div>
  );
}
