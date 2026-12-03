import { useCallback, useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { AddTab } from "./components/AddTab";
import { AuthScreen } from "./components/AuthScreen";
import { BottomNav, type TabKey } from "./components/BottomNav";
import { CalendarModal } from "./components/CalendarModal";
import { InsightsTab } from "./components/InsightsTab";
import { ProfileTab } from "./components/ProfileTab";
import { TodayTab } from "./components/TodayTab";
import { TopBar } from "./components/TopBar";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { api } from "./lib/api";
import { todayIso } from "./lib/date";
import type { DaySummary, MealResponse } from "./types/api";

function TrackerShell() {
  const { user, loading } = useAuth();
  const [tab, setTab] = useState<TabKey>("today");
  const [selectedDate, setSelectedDate] = useState<string>(todayIso);
  const [calendarOpen, setCalendarOpen] = useState(false);
  const [day, setDay] = useState<DaySummary | null>(null);
  const [mealToFix, setMealToFix] = useState<MealResponse | null>(null);
  const [dark, setDark] = useState(() => localStorage.getItem("meals_theme") === "dark");

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("meals_theme", dark ? "dark" : "light");
  }, [dark]);

  const loadDay = useCallback(async () => {
    if (!user) return;
    const summary = await api.getDaySummary(selectedDate);
    setDay(summary);
  }, [user, selectedDate]);

  useEffect(() => {
    loadDay().catch(() => {});
  }, [loadDay]);

  async function handleToggleHabit(habitKey: string, completed: boolean) {
    // Optimistic update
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
    await api.toggleHabit({ log_date: selectedDate, habit_key: habitKey, completed });
    await loadDay();
  }

  async function handleDeleteMeal(mealId: string) {
    await api.deleteMeal(mealId);
    await loadDay();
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

      <main className="flex-1 max-w-lg w-full mx-auto px-4 pt-4 pb-28">
        {!day ? (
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
