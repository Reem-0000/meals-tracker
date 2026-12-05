import { useCallback, useEffect, useRef, useState } from "react";
import { AlertTriangle, Loader2, RefreshCw, X } from "lucide-react";
import { AddTab, type AnalysisBannerState } from "./components/AddTab";
import { AuthScreen } from "./components/AuthScreen";
import { BottomNav, type TabKey } from "./components/BottomNav";
import { CalendarModal } from "./components/CalendarModal";
import { InsightsTab } from "./components/InsightsTab";
import { ProfileTab } from "./components/ProfileTab";
import { TodayTab } from "./components/TodayTab";
import { TopBar } from "./components/TopBar";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { api, ApiError } from "./lib/api";
import { todayIso } from "./lib/date";
import type { DaySummary, MealCategory, MealResponse, PhotoAttachment } from "./types/api";

function TrackerShell() {
  const { user, loading } = useAuth();
  const [tab, setTab] = useState<TabKey>("today");
  const [selectedDate, setSelectedDate] = useState<string>(todayIso);
  const [calendarOpen, setCalendarOpen] = useState(false);
  const [day, setDay] = useState<DaySummary | null>(null);
  const [dayError, setDayError] = useState("");
  const [actionError, setActionError] = useState("");
  const [mealToFix, setMealToFix] = useState<MealResponse | null>(null);
  const [analysisState, setAnalysisState] = useState<AnalysisBannerState | null>(null);
  const [dark, setDark] = useState(() => localStorage.getItem("meals_theme") === "dark");

  const pollRunRef = useRef(0);
  const selectedDateRef = useRef(selectedDate);

  useEffect(() => {
    selectedDateRef.current = selectedDate;
  }, [selectedDate]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("meals_theme", dark ? "dark" : "light");
  }, [dark]);

  // Cancel any active polling loop if TrackerShell unmounts
  useEffect(() => {
    return () => {
      pollRunRef.current += 1;
    };
  }, []);

  const loadDay = useCallback(async () => {
    if (!user) return;
    setDayError("");
    try {
      const summary = await api.getDaySummary(selectedDate);
      setDay(summary);
    } catch (err) {
      setDayError(err instanceof ApiError ? err.message : "Unable to load daily summary.");
    }
  }, [user, selectedDate]);

  useEffect(() => {
    loadDay();
  }, [loadDay]);

  async function handleToggleHabit(habitKey: string, completed: boolean) {
    setActionError("");
    const previous = day;
    setDay((prev) =>
      prev
        ? {
            ...prev,
            habits: prev.habits.map((h) =>
              h.habit.key === habitKey ? { ...h, completed } : h
            ),
          }
        : prev
    );
    try {
      await api.toggleHabit({ log_date: selectedDate, habit_key: habitKey, completed });
      await loadDay();
    } catch (err) {
      setDay(previous);
      setActionError(err instanceof ApiError ? err.message : "Could not update habit.");
    }
  }

  async function handleDeleteMeal(mealId: string) {
    setActionError("");
    try {
      await api.deleteMeal(mealId);
      await loadDay();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "Could not delete meal.");
    }
  }

  async function handleSubmitAnalysis(payload: {
    log_date: string;
    logged_time: string;
    category: MealCategory;
    text: string;
    photos: PhotoAttachment[];
    meal_id_to_fix?: string | null;
  }): Promise<boolean> {
    const runId = ++pollRunRef.current;
    setAnalysisState({ running: true, kind: "info", text: "Analyzing your meal with AI..." });

    try {
      const job = await api.analyzeMeal(payload);

      // Poll up to 150s (125 * 1.2s), longer than AGY_TIMEOUT_SECONDS=120
      void (async () => {
        for (let attempt = 0; attempt < 125; attempt++) {
          await new Promise((r) => setTimeout(r, 1200));
          if (pollRunRef.current !== runId) return;
          try {
            const polled = await api.getAnalysisJob(job.job_id);
            if (pollRunRef.current !== runId) return;
            if (polled.status === "done") {
              if (selectedDateRef.current === payload.log_date) {
                await loadDay();
              }
              setAnalysisState({
                running: false,
                kind: "ok",
                text: polled.reply || "Meal logged!",
              });
              return;
            }
            if (polled.status === "error") {
              setAnalysisState({
                running: false,
                kind: "err",
                text: polled.error || "Analysis failed.",
              });
              return;
            }
          } catch (err) {
            if (pollRunRef.current !== runId) return;
            setAnalysisState({
              running: false,
              kind: "err",
              text: err instanceof ApiError ? err.message : "Lost connection while polling.",
            });
            return;
          }
        }
        if (pollRunRef.current === runId) {
          setAnalysisState({
            running: false,
            kind: "err",
            text: "Timed out waiting for AI analysis.",
          });
        }
      })();

      return true;
    } catch (err) {
      setAnalysisState({
        running: false,
        kind: "err",
        text: err instanceof ApiError ? err.message : "Failed to submit meal.",
      });
      return false;
    }
  }

  if (loading) {
    return (
      <div className="min-h-dvh flex items-center justify-center">
        <Loader2 className="w-6 h-6 animate-spin text-emerald-600" />
      </div>
    );
  }

  if (!user) {
    return <AuthScreen />;
  }

  return (
    <div className="min-h-dvh flex flex-col">
      <TopBar
        selectedDate={selectedDate}
        onOpenCalendar={() => setCalendarOpen(true)}
        dark={dark}
        onToggleDark={() => setDark((d) => !d)}
      />

      <main className="flex-1 max-w-lg w-full mx-auto px-4 pt-4 pb-28 space-y-3">
        {/* Global analysis banner when viewing other tabs */}
        {analysisState && tab !== "add" && (
          <div
            className={`rounded-2xl px-3.5 py-2.5 text-xs font-medium flex items-center justify-between gap-2 ${
              analysisState.kind === "ok"
                ? "bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800"
                : analysisState.kind === "err"
                  ? "bg-rose-50 dark:bg-rose-950/50 text-rose-600 dark:text-rose-300 border border-rose-200 dark:border-rose-900"
                  : "bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 border border-slate-200 dark:border-slate-800"
            }`}
          >
            <span className="inline-flex items-center gap-2">
              {analysisState.running && <Loader2 className="w-3.5 h-3.5 animate-spin shrink-0" />}
              {analysisState.text}
            </span>
            {!analysisState.running && (
              <button
                type="button"
                aria-label="Dismiss notification"
                onClick={() => setAnalysisState(null)}
                className="opacity-70 hover:opacity-100"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        )}

        {actionError && (
          <div className="rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 px-3.5 py-2.5 text-xs font-medium text-rose-600 dark:text-rose-300 flex items-center justify-between">
            <span>{actionError}</span>
            <button type="button" onClick={() => setActionError("")} aria-label="Dismiss error">
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {dayError && !day ? (
          <div className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-8 text-center space-y-3">
            <AlertTriangle className="w-8 h-8 text-amber-500 mx-auto" />
            <p className="text-sm font-bold text-slate-800 dark:text-slate-100">
              Could not load your day
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">{dayError}</p>
            <button
              type="button"
              onClick={loadDay}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-2xl bg-emerald-600 text-white text-xs font-semibold"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Retry
            </button>
          </div>
        ) : !day ? (
          <div className="py-20 flex items-center justify-center">
            <Loader2 className="w-6 h-6 animate-spin text-emerald-600" />
          </div>
        ) : (
          <>
            {tab === "today" && (
              <TodayTab
                day={day}
                onToggleHabit={handleToggleHabit}
                onDeleteMeal={handleDeleteMeal}
                onFixMeal={(meal) => {
                  setMealToFix(meal);
                  setTab("add");
                }}
                onGoToAdd={() => setTab("add")}
              />
            )}
            {tab === "add" && (
              <AddTab
                selectedDate={selectedDate}
                day={day}
                mealToFix={mealToFix}
                onClearMealToFix={() => setMealToFix(null)}
                onToggleHabit={handleToggleHabit}
                onRefreshDay={loadDay}
                analysisState={analysisState}
                onSubmitAnalysis={handleSubmitAnalysis}
              />
            )}
            {tab === "insights" && (
              <InsightsTab
                selectedDate={selectedDate}
                insight={day.insight}
                onRefreshDay={loadDay}
              />
            )}
            {tab === "profile" && <ProfileTab onProfileSaved={loadDay} />}
          </>
        )}
      </main>

      <BottomNav activeTab={tab} onChange={setTab} />

      <CalendarModal
        open={calendarOpen}
        selectedDate={selectedDate}
        onSelectDate={(iso) => setSelectedDate(iso)}
        onClose={() => setCalendarOpen(false)}
      />
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <TrackerShell />
    </AuthProvider>
  );
}
