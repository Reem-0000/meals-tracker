import React, { useEffect, useRef, useState } from "react";
import {
  Camera,
  Check,
  Image as ImageIcon,
  Loader2,
  Minus,
  Plus,
  Send,
  Sparkles,
  X,
} from "lucide-react";
import { api, ApiError } from "../lib/api";
import { displayWeight, nowLocalHHMM, toKg, weightUnitLabel } from "../lib/date";
import type { DaySummary, MealCategory, MealResponse, PhotoAttachment } from "../types/api";

export interface AnalysisBannerState {
  running: boolean;
  kind: "info" | "ok" | "err";
  text: string;
}

interface AddTabProps {
  selectedDate: string;
  day: DaySummary;
  mealToFix: MealResponse | null;
  onClearMealToFix: () => void;
  onToggleHabit: (habitKey: string, completed: boolean) => Promise<void>;
  onRefreshDay: () => Promise<void>;
  analysisState: AnalysisBannerState | null;
  onSubmitAnalysis: (payload: {
    log_date: string;
    logged_time: string;
    category: MealCategory;
    text: string;
    photos: PhotoAttachment[];
    meal_id_to_fix?: string | null;
  }) => Promise<boolean>;
}

const CATEGORIES: { key: MealCategory; label: string }[] = [
  { key: "breakfast", label: "Breakfast" },
  { key: "lunch", label: "Lunch" },
  { key: "dinner", label: "Dinner" },
  { key: "snack", label: "Snack" },
  { key: "drink", label: "Drink" },
  { key: "sport", label: "Sport" },
];

function fileToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(new Error("Failed to read photo."));
    reader.readAsDataURL(file);
  });
}

export function AddTab({
  selectedDate,
  day,
  mealToFix,
  onClearMealToFix,
  onToggleHabit,
  onRefreshDay,
  analysisState,
  onSubmitAnalysis,
}: AddTabProps) {
  const unitLabel = weightUnitLabel(day.unit_system);
  const [weightVal, setWeightVal] = useState<string>(() =>
    day.weight.current_kg !== null
      ? displayWeight(day.weight.current_kg, day.unit_system).toFixed(1)
      : day.unit_system === "imperial"
        ? "154.0"
        : "70.0"
  );
  const [weightMsg, setWeightMsg] = useState("");

  const [category, setCategory] = useState<MealCategory>(mealToFix?.category ?? "lunch");
  const [text, setText] = useState("");
  const [photos, setPhotos] = useState<PhotoAttachment[]>([]);
  const [photoErr, setPhotoErr] = useState("");

  const cameraRef = useRef<HTMLInputElement>(null);
  const galleryRef = useRef<HTMLInputElement>(null);

  const analyzing = !!analysisState?.running;

  useEffect(() => {
    if (day.weight.current_kg !== null) {
      setWeightVal(displayWeight(day.weight.current_kg, day.unit_system).toFixed(1));
    }
  }, [day.weight.current_kg, day.unit_system]);

  useEffect(() => {
    if (mealToFix) {
      setCategory(mealToFix.category);
    }
  }, [mealToFix]);

  function stepWeight(delta: number) {
    const isImperial = day.unit_system === "imperial";
    const fallback = isImperial ? 154.0 : 70.0;
    const minVal = isImperial ? 44 : 20;
    const maxVal = isImperial ? 770 : 350;
    const num = parseFloat(weightVal) || fallback;
    const next = Math.max(minVal, Math.min(maxVal, Math.round((num + delta) * 10) / 10));
    setWeightVal(next.toFixed(1));
  }

  async function saveWeight() {
    const num = parseFloat(weightVal);
    if (Number.isNaN(num)) return;
    const kg = toKg(num, day.unit_system);
    if (kg < 20 || kg > 350) {
      setWeightMsg("Out of range");
      return;
    }
    setWeightMsg("Saving...");
    try {
      await api.upsertWeight({ log_date: selectedDate, weight_kg: kg });
      await onRefreshDay();
      setWeightMsg("Saved!");
      setTimeout(() => setWeightMsg(""), 2000);
    } catch (err) {
      setWeightMsg(err instanceof ApiError ? err.message : "Error saving");
    }
  }

  async function handleFiles(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    if (!files.length) return;
    setPhotoErr("");
    const added: PhotoAttachment[] = [];
    for (const f of files.slice(0, 4 - photos.length)) {
      if (f.size > 5 * 1024 * 1024) {
        setPhotoErr(`"${f.name}" exceeds the 5 MB photo limit.`);
        continue;
      }
      const data_url = await fileToDataUrl(f);
      added.push({ filename: f.name || "meal.jpg", data_url });
    }
    setPhotos((prev) => [...prev, ...added].slice(0, 4));
    e.target.value = "";
  }

  async function submitMeal(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim() && photos.length === 0) return;
    const started = await onSubmitAnalysis({
      log_date: selectedDate,
      logged_time: nowLocalHHMM(),
      category,
      text: text.trim(),
      photos,
      meal_id_to_fix: mealToFix?.id ?? null,
    });
    if (started) {
      setText("");
      setPhotos([]);
      if (mealToFix) onClearMealToFix();
    }
  }

  return (
    <div className="space-y-4">
      {/* 1. AI Meal / Photo / Fix Composer */}
      <form
        onSubmit={submitMeal}
        className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 shadow-sm p-4 space-y-3.5"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
            <Sparkles className="w-4 h-4 text-emerald-500" />
            <span>{mealToFix ? "Fix Existing Meal with AI" : "Log Meal with AI"}</span>
          </h2>
          {mealToFix && (
            <button
              type="button"
              onClick={onClearMealToFix}
              className="text-xs font-semibold text-slate-400 hover:text-slate-600 inline-flex items-center gap-1"
            >
              Cancel <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {mealToFix && (
          <div className="rounded-2xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900 px-3 py-2 text-xs text-amber-800 dark:text-amber-200">
            Correcting: <strong>{mealToFix.title}</strong> ({Math.round(mealToFix.totals.calories)}{" "}
            kcal)
          </div>
        )}

        {/* Category Pills */}
        <div className="flex gap-1.5 overflow-x-auto no-scrollbar pb-0.5">
          {CATEGORIES.map((c) => (
            <button
              key={c.key}
              type="button"
              onClick={() => setCategory(c.key)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-semibold shrink-0 transition-all ${
                category === c.key
                  ? "bg-emerald-600 text-white shadow-xs"
                  : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300"
              }`}
            >
              {c.label}
            </button>
          ))}
        </div>

        <textarea
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={
            mealToFix
              ? "What should be changed? e.g., 'It was 200g tofu instead of 100g, plus 1 tbsp olive oil'"
              : "Describe what you ate or snap a photo below..."
          }
          className="w-full rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 p-3.5 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/40 focus:border-emerald-500 resize-none"
        />

        {/* Hidden file inputs */}
        <input
          ref={cameraRef}
          type="file"
          accept="image/*"
          capture="environment"
          onChange={handleFiles}
          className="hidden"
        />
        <input
          ref={galleryRef}
          type="file"
          accept="image/*"
          multiple
          onChange={handleFiles}
          className="hidden"
        />

        {photoErr && (
          <div className="rounded-2xl bg-rose-50 dark:bg-rose-950/40 px-3 py-2 text-xs text-rose-600 dark:text-rose-300">
            {photoErr}
          </div>
        )}

        {/* Attached Photos Preview */}
        {photos.length > 0 && (
          <div className="flex gap-2 overflow-x-auto pb-1">
            {photos.map((p, idx) => (
              <div key={`${p.filename}-${idx}`} className="relative w-16 h-16 shrink-0">
                <img
                  src={p.data_url}
                  alt={p.filename}
                  className="w-full h-full object-cover rounded-2xl border border-slate-200 dark:border-slate-700"
                />
                <button
                  type="button"
                  aria-label="Remove photo"
                  onClick={() => setPhotos((prev) => prev.filter((_, i) => i !== idx))}
                  className="absolute -top-1.5 -right-1.5 w-5 h-5 rounded-full bg-slate-900 text-white flex items-center justify-center shadow"
                >
                  <X className="w-3 h-3" />
                </button>
              </div>
            ))}
          </div>
        )}

        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={analyzing || photos.length >= 4}
            onClick={() => cameraRef.current?.click()}
            className="px-3.5 py-2.5 rounded-2xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold inline-flex items-center gap-1.5 active:scale-95 transition-transform"
          >
            <Camera className="w-4 h-4" />
            Snap
          </button>
          <button
            type="button"
            disabled={analyzing || photos.length >= 4}
            onClick={() => galleryRef.current?.click()}
            className="px-3.5 py-2.5 rounded-2xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold inline-flex items-center gap-1.5 active:scale-95 transition-transform"
          >
            <ImageIcon className="w-4 h-4" />
            Pick
          </button>
          <button
            type="submit"
            disabled={analyzing || (!text.trim() && photos.length === 0)}
            className="flex-1 py-2.5 px-4 rounded-2xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md shadow-emerald-600/20 inline-flex items-center justify-center gap-1.5 active:scale-[0.99] transition-all"
          >
            {analyzing ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Analyzing...
              </>
            ) : (
              <>
                <Send className="w-3.5 h-3.5" />
                {mealToFix ? "Apply Fix" : "Log Meal"}
              </>
            )}
          </button>
        </div>

        {analysisState && (
          <div
            className={`rounded-2xl px-3.5 py-2.5 text-xs font-medium ${
              analysisState.kind === "ok"
                ? "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300"
                : analysisState.kind === "err"
                  ? "bg-rose-50 dark:bg-rose-950/40 text-rose-600 dark:text-rose-300"
                  : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300"
            }`}
          >
            {analysisState.text}
          </div>
        )}
      </form>

      {/* 2. Daily Weight Stepper */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 shadow-sm p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">Daily Weight</h2>
          {weightMsg && (
            <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">
              {weightMsg}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            aria-label="Decrease weight"
            onClick={() => stepWeight(-0.1)}
            className="w-11 h-11 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center text-slate-700 dark:text-slate-200 active:scale-95"
          >
            <Minus className="w-4 h-4" />
          </button>
          <input
            type="number"
            step="0.1"
            inputMode="decimal"
            value={weightVal}
            onChange={(e) => setWeightVal(e.target.value)}
            className="flex-1 text-center font-bold text-lg py-2 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 tabular-nums"
          />
          <button
            type="button"
            aria-label="Increase weight"
            onClick={() => stepWeight(0.1)}
            className="w-11 h-11 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center text-slate-700 dark:text-slate-200 active:scale-95"
          >
            <Plus className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={saveWeight}
            className="px-4 h-11 rounded-2xl bg-emerald-600 text-white text-xs font-semibold shadow-sm active:scale-95"
          >
            Save {unitLabel}
          </button>
        </div>
      </section>

      {/* 3. 1-Click Habits & Supplements */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 shadow-sm p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            1-Click Habits &amp; Supplements
          </h2>
          <span className="text-[11px] text-slate-400">Tap to log</span>
        </div>
        <div className="grid grid-cols-2 gap-2">
          {day.habits.map(({ habit, completed }) => (
            <button
              key={habit.key}
              type="button"
              onClick={() => onToggleHabit(habit.key, !completed)}
              className={`p-3 rounded-2xl border text-left flex items-center justify-between gap-2 transition-all active:scale-[0.98] ${
                completed
                  ? "bg-emerald-50 dark:bg-emerald-950/40 border-emerald-400 dark:border-emerald-700"
                  : "bg-slate-50 dark:bg-slate-800/60 border-slate-200/70 dark:border-slate-700"
              }`}
            >
              <div className="flex items-center gap-2 min-w-0">
                <span className="text-lg">{habit.icon}</span>
                <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                  {habit.label}
                </span>
              </div>
              <span
                className={`w-5 h-5 rounded-full flex items-center justify-center shrink-0 ${
                  completed
                    ? "bg-emerald-600 text-white"
                    : "border border-slate-300 dark:border-slate-600"
                }`}
              >
                {completed && <Check className="w-3 h-3" />}
              </span>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
