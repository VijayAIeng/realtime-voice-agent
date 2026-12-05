export type BotState = "offline" | "loading" | "idle" | "listening" | "thinking" | "speaking";

export type Bubble = {
  role: "user" | "assistant" | "notice";
  text: string;
  turn?: number;
};

export type Metrics = {
  total_ms: number;
  source: string;
  endpoint_ms?: number;
  asr_final_ms?: number;
  llm_first_token_ms?: number;
  tts_first_ms?: number;
};

export type Session = { id: string; title: string };

export type ModelRow = {
  key: string;
  role: "vad" | "asr" | "llm" | "tts";
  name: string;
  job: string;
  why: string;
  licence: string;
  size_mb: number;
  source: string;
  active: boolean;
  downloaded: boolean;
  state?: "waiting" | "downloading" | "loading" | "ready" | "error";
  percent?: number;
  load_ms?: number | null;
  error?: string | null;
};

export type ModelReport = { ready: boolean; models: ModelRow[] };

export type TestResult = { output: string; total_ms: number; first_word_ms?: number };

export type Stats = {
  latency: Record<"voice" | "text", { count: number; p50: number; p95: number }>;
  response_cache: { size: number; hits: number; misses: number };
  audio_cache: { size: number; hits: number; misses: number } | null;
};
