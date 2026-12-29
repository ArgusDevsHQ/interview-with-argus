"use client";

import { useEffect, useRef, useState } from "react";
import { fetchDefaults, runExplore } from "@/lib/api";
import type { DefaultsResponse, ExploreResponse } from "@/lib/types";

function formatPct(value: number): string {
  return `${(value * 100).toFixed(2)}%`;
}

function formatUsd(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

export default function HomePage() {
  const [defaults, setDefaults] = useState<DefaultsResponse | null>(null);
  const [defaultsLoading, setDefaultsLoading] = useState(true);
  const [explore, setExplore] = useState<ExploreResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const exploreControllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchDefaults(controller.signal)
      .then((data) => setDefaults(data))
      .catch((err) => {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : String(err));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setDefaultsLoading(false);
        }
      });
    return () => {
      controller.abort();
      exploreControllerRef.current?.abort();
    };
  }, []);

  async function handleRunExplore() {
    if (!defaults) return;
    exploreControllerRef.current?.abort();
    const controller = new AbortController();
    exploreControllerRef.current = controller;

    setLoading(true);
    setError(null);
    try {
      const data = await runExplore(
        {
          plan: defaults.plan,
          num_scenarios: defaults.num_scenarios,
          seed: defaults.seed,
        },
        controller.signal,
      );
      if (!controller.signal.aborted) {
        setExplore(data);
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(err instanceof Error ? err.message : String(err));
      }
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }

  const targetPctLabel = defaults
    ? `${Math.round(defaults.plan.success_threshold * 100)}%`
    : "target";

  return (
    <main className="mx-auto max-w-5xl px-6 py-10">
      <header className="mb-8 border-b border-gray-200 pb-6">
        <h1 className="text-2xl font-semibold tracking-tight text-gray-900">
          Retirement What-If Explorer
        </h1>
        <p className="mt-2 text-sm text-gray-600">
          Starter shell connected to the local FastAPI backend. Replace or expand this page
          into an interactive, responsive what-if explorer.
        </p>
      </header>

      {error && (
        <div
          role="alert"
          className="mb-6 rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800"
        >
          {error}
        </div>
      )}

      <section className="mb-6 rounded-lg border border-gray-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-medium text-gray-900">Baseline Household Plan</h2>
            {defaults ? (
              <p className="mt-1 text-sm text-gray-600">
                Starting portfolio{" "}
                {formatUsd(
                  defaults.plan.initial_cash +
                    defaults.plan.initial_bonds +
                    defaults.plan.initial_equities,
                )}{" "}
                · Spending {formatUsd(defaults.plan.annual_spending)}/yr ·{" "}
                {defaults.plan.horizon_years} years · {defaults.options.length} what-if options ·{" "}
                {defaults.num_scenarios.toLocaleString()} scenarios
              </p>
            ) : defaultsLoading ? (
              <p className="mt-1 text-sm text-gray-500">Loading defaults from API…</p>
            ) : (
              <p className="mt-1 text-sm text-gray-500">
                Could not load defaults. Check that the backend API is running on port 8000.
              </p>
            )}
          </div>

          <button
            type="button"
            onClick={handleRunExplore}
            disabled={!defaults || loading}
            aria-busy={loading}
            className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Running all what-ifs…" : "Run What-If Exploration"}
          </button>
        </div>
      </section>

      {explore && (
        <section className="rounded-lg border border-gray-200 bg-white p-5" aria-live="polite">
          <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <h2 className="text-base font-medium text-gray-900">
                Top 15 of {explore.results.length} options
              </h2>
              <p className="text-sm text-gray-600">
                Base plan: {formatPct(explore.base_metrics.success_rate)} success · Median ending{" "}
                {formatUsd(explore.base_metrics.median_ending_balance)} · P10{" "}
                {formatUsd(explore.base_metrics.p10_ending_balance)}
              </p>
            </div>
            <span className="font-mono text-xs text-gray-500">
              API elapsed: {(explore.elapsed_ms / 1000).toFixed(2)}s (
              {explore.num_scenarios.toLocaleString()} scenarios)
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-gray-200 text-xs uppercase text-gray-500">
                <tr>
                  <th scope="col" className="py-2 pr-4">
                    Option
                  </th>
                  <th scope="col" className="py-2 pr-4">
                    Category
                  </th>
                  <th scope="col" className="py-2 pr-4">
                    Success Rate
                  </th>
                  <th scope="col" className="py-2 pr-4">
                    Median Ending
                  </th>
                  <th scope="col" className="py-2">
                    Target
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {explore.results.slice(0, 15).map((item) => (
                  <tr key={item.option.id}>
                    <td className="py-2 pr-4 font-medium text-gray-900">{item.option.label}</td>
                    <td className="py-2 pr-4 font-mono text-xs text-gray-600">
                      {item.option.category}
                    </td>
                    <td className="py-2 pr-4 tabular-nums">
                      {formatPct(item.metrics.success_rate)}
                    </td>
                    <td className="py-2 pr-4 tabular-nums">
                      {formatUsd(item.metrics.median_ending_balance)}
                    </td>
                    <td className="py-2">
                      <span
                        className={
                          item.metrics.meets_target
                            ? "rounded bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700"
                            : "rounded bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-600"
                        }
                      >
                        {item.metrics.meets_target ? `Meets ${targetPctLabel}` : "Below target"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </main>
  );
}
