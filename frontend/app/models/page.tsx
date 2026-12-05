"use client";

import { useEffect, useState } from "react";

import { ModelCard } from "@/components/ModelCard";
import { api } from "@/lib/api";
import type { ModelReport } from "@/lib/types";

export default function ModelsPage() {

  const [report, setReport] = useState<ModelReport | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const load = () =>
      api<ModelReport>("models")
        .then((data) => {
          setReport(data);
          setFailed(false);
        })
        .catch(() => setFailed(true));

    void load();
    const timer = setInterval(load, 2000);

    return () => clearInterval(timer);
  }, []);

  const active = report?.models.filter((model) => model.active) ?? [];
  const optional = report?.models.filter((model) => !model.active) ?? [];

  return (
    <main className="mx-auto w-full max-w-6xl p-4">
      <h1 className="text-2xl font-bold">Models</h1>
      <p className="mt-1 text-muted">
        Every model runs on this computer. {report?.ready ? "All active models are ready." : "Models are being prepared."}
      </p>
      {failed && <p className="mt-2 text-warm">The backend is not answering. Start it with: python run.py</p>}

      {[["In use now", active], ["Other choices", optional]].map(([title, list]) => (
        <section key={title as string}>
          <h2 className="mt-6 mb-3 text-lg font-semibold">{title as string}</h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {(list as ModelReport["models"]).map((model) => (
              <ModelCard key={model.key} model={model} ready={report?.ready ?? false} />
            ))}
          </div>
        </section>
      ))}
    </main>
  );
}
