import { useState } from "react";
import { AlertCircle, CheckCircle2, Lightbulb, Loader2, RefreshCw, Sparkles } from "lucide-react";
import { api, ApiError } from "../lib/api";
import type { DailyInsight } from "../types/api";

interface InsightsTabProps {
  selectedDate: string;
  insight: DailyInsight | null;
  onRefreshDay: () => Promise<void>;
}

export function InsightsTab({ selectedDate, insight, onRefreshDay }: InsightsTabProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleGenerate() {
    setBusy(true);
    setError("");
    try {
      await api.generateInsights(selectedDate);
      await onRefreshDay();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not generate insights.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <section className="rounded-3xl bg-gradient-to-br from-emerald-600 to-teal-700 text-white p-5 shadow-lg shadow-emerald-600/20">
        <div className="flex items-start justify-between gap-3">
          <div>
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold bg-white/15 px-2.5 py-1 rounded-full">
              <Sparkles className="w-3.5 h-3.5" />
              AI Nutrition Coach
            </div>
            <h2 className="text-lg font-bold mt-2">Daily Insights</h2>
            <p className="text-xs text-emerald-50/90 mt-1">
              Personalized analysis of your macros, micronutrients, and Daily Dozen for{" "}
              {selectedDate}.
            </p>
          </div>
          <button
            type="button"
            disabled={busy}
            onClick={handleGenerate}
            className="shrink-0 px-3.5 py-2 rounded-2xl bg-white text-emerald-700 font-semibold text-xs shadow-sm inline-flex items-center gap-1.5 active:scale-95 disabled:opacity-70"
          >
            {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
            {insight ? "Refresh" : "Generate"}
          </button>
        </div>
      </section>

      {error && (
        <div className="rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 p-3.5 text-xs font-medium text-rose-600 dark:text-rose-300">
          {error}
        </div>
      )}

      {!insight ? (
        <div className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-8 text-center">
          <Sparkles className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
          <p className="text-sm font-bold text-slate-800 dark:text-slate-100">
            Ready to review your day
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Tap Generate above to get tailored feedback and next-meal ideas from AGY.
          </p>
        </div>
      ) : (
        <>
          <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5">
              Summary
            </h3>
            <p className="text-sm leading-relaxed text-slate-800 dark:text-slate-100">
              {insight.summary}
            </p>
          </section>

          {insight.highlights.length > 0 && (
            <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" />
                Highlights
              </h3>
              <ul className="space-y-1.5">
                {insight.highlights.map((item, idx) => (
                  <li key={idx} className="text-xs text-slate-700 dark:text-slate-200 flex gap-2">
                    <span className="text-emerald-500">•</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {insight.gaps.length > 0 && (
            <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wider text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                <AlertCircle className="w-4 h-4" />
                Focus Areas
              </h3>
              <ul className="space-y-1.5">
                {insight.gaps.map((item, idx) => (
                  <li key={idx} className="text-xs text-slate-700 dark:text-slate-200 flex gap-2">
                    <span className="text-amber-500">•</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {insight.suggestions.length > 0 && (
            <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wider text-sky-600 dark:text-sky-400 flex items-center gap-1.5">
                <Lightbulb className="w-4 h-4" />
                Next-Meal Ideas
              </h3>
              <ul className="space-y-1.5">
                {insight.suggestions.map((item, idx) => (
                  <li key={idx} className="text-xs text-slate-700 dark:text-slate-200 flex gap-2">
                    <span className="text-sky-500">•</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
