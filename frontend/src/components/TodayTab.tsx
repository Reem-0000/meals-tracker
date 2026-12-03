import { useState } from "react";
import {
  Check,
  ChevronDown,
  ChevronUp,
  Pencil,
  Scale,
  Trash2,
  Utensils,
} from "lucide-react";
import { displayWeight, weightUnitLabel } from "../lib/date";
import type { DaySummary, MealResponse, WeightPoint } from "../types/api";

interface TodayTabProps {
  day: DaySummary;
  onToggleHabit: (habitKey: string, completed: boolean) => Promise<void>;
  onDeleteMeal: (mealId: string) => Promise<void>;
  onFixMeal: (meal: MealResponse) => void;
  onGoToAdd: () => void;
}

function MacroBar({
  label,
  value,
  target,
  unit,
  colorClass,
}: {
  label: string;
  value: number;
  target: number;
  unit: string;
  colorClass: string;
}) {
  const pct = target > 0 ? Math.min(100, Math.round((value / target) * 100)) : 0;
  return (
    <div className="space-y-1">
      <div className="flex items-baseline justify-between text-xs">
        <span className="font-semibold text-slate-600 dark:text-slate-300">{label}</span>
        <span className="text-slate-500 dark:text-slate-400 tabular-nums">
          <strong className="text-slate-900 dark:text-white">{Math.round(value)}</strong>/
          {Math.round(target)}
          {unit}
        </span>
      </div>
      <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${colorClass}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

function WeightSparkline({ points }: { points: WeightPoint[] }) {
  if (points.length < 2) return null;
  const values = points.map((p) => p.weight_kg);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const width = 160;
  const height = 42;
  const coords = points.map((p, idx) => {
    const x = (idx / (points.length - 1)) * (width - 8) + 4;
    const y = height - 6 - ((p.weight_kg - min) / span) * (height - 12);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-36 h-11 overflow-visible">
      <polyline
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="text-emerald-500"
        points={coords.join(" ")}
      />
      {coords.slice(-1).map((pt) => {
        const [cx, cy] = pt.split(",");
        return (
          <circle
            key={pt}
            cx={cx}
            cy={cy}
            r="3.5"
            className="fill-emerald-500 stroke-white dark:stroke-slate-900"
            strokeWidth="2"
          />
        );
      })}
    </svg>
  );
}

export function TodayTab({
  day,
  onToggleHabit,
  onDeleteMeal,
  onFixMeal,
  onGoToAdd,
}: TodayTabProps) {
  const [showNutrients, setShowNutrients] = useState(true);
  const [expandedMeals, setExpandedMeals] = useState<Record<string, boolean>>({});
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const unitLabel = weightUnitLabel(day.unit_system);

  const calPct =
    day.targets.calories > 0
      ? Math.min(100, Math.round((day.totals.calories / day.targets.calories) * 100))
      : 0;
  const remainingCal = Math.round(day.targets.calories - day.totals.calories);

  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const strokeOffset = circumference * (1 - calPct / 100);

  const micros = [
    { label: "Iron", val: day.totals.iron_mg, tgt: day.targets.iron_mg, unit: "mg" },
    { label: "Calcium", val: day.totals.calcium_mg, tgt: day.targets.calcium_mg, unit: "mg" },
    { label: "Vit C", val: day.totals.vitamin_c_mg, tgt: day.targets.vitamin_c_mg, unit: "mg" },
    { label: "Vit D", val: day.totals.vitamin_d_ug, tgt: day.targets.vitamin_d_ug, unit: "µg" },
    { label: "Vit B12", val: day.totals.vitamin_b12_ug, tgt: day.targets.vitamin_b12_ug, unit: "µg" },
  ];

  const allExpanded =
    day.meals.length > 0 && day.meals.every((m) => expandedMeals[m.id]);

  function toggleAllMeals() {
    const next: Record<string, boolean> = {};
    for (const m of day.meals) next[m.id] = !allExpanded;
    setExpandedMeals(next);
  }

  return (
    <div className="space-y-4">
      {/* 1. Hero Calories & Macros Card */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 shadow-sm p-5">
        <div className="flex items-center gap-5">
          {/* Circular Calorie Ring */}
          <div className="relative w-28 h-28 shrink-0 flex items-center justify-center">
            <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
              <circle
                cx="50"
                cy="50"
                r={radius}
                fill="none"
                strokeWidth="9"
                className="stroke-slate-100 dark:stroke-slate-800"
              />
              <circle
                cx="50"
                cy="50"
                r={radius}
                fill="none"
                strokeWidth="9"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={strokeOffset}
                className={`transition-all duration-700 ${
                  remainingCal < 0 ? "stroke-amber-500" : "stroke-emerald-500"
                }`}
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
              <span className="text-xl font-extrabold tracking-tight text-slate-900 dark:text-white tabular-nums">
                {Math.round(day.totals.calories)}
              </span>
              <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                / {Math.round(day.targets.calories)} kcal
              </span>
            </div>
          </div>

          {/* Macro Bars */}
          <div className="flex-1 space-y-2.5">
            <MacroBar
              label="Protein"
              value={day.totals.protein_g}
              target={day.targets.protein_g}
              unit="g"
              colorClass="bg-emerald-500"
            />
            <MacroBar
              label="Carbs"
              value={day.totals.carbs_g}
              target={day.targets.carbs_g}
              unit="g"
              colorClass="bg-sky-500"
            />
            <MacroBar
              label="Fat"
              value={day.totals.fat_g}
              target={day.targets.fat_g}
              unit="g"
              colorClass="bg-amber-500"
            />
            <MacroBar
              label="Fiber"
              value={day.totals.fiber_g}
              target={day.targets.fiber_g}
              unit="g"
              colorClass="bg-teal-500"
            />
          </div>
        </div>

        <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
          <span className="text-slate-500 dark:text-slate-400">
            {remainingCal >= 0 ? (
              <>
                <strong className="text-emerald-600 dark:text-emerald-400">
                  {remainingCal} kcal
                </strong>{" "}
                remaining today
              </>
            ) : (
              <>
                <strong className="text-amber-600 dark:text-amber-400">
                  {Math.abs(remainingCal)} kcal
                </strong>{" "}
                over target
              </>
            )}
          </span>
          <span className="font-semibold text-slate-500 dark:text-slate-400">{calPct}%</span>
        </div>
      </section>

      {/* 2. Daily Weight Summary Card */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 shadow-sm p-4 flex items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 dark:text-slate-400">
            <Scale className="w-3.5 h-3.5 text-emerald-500" />
            <span>Weight</span>
          </div>
          {day.weight.current_kg !== null ? (
            <div className="mt-1 flex items-baseline gap-2">
              <span className="text-2xl font-bold text-slate-900 dark:text-white tabular-nums">
                {displayWeight(day.weight.current_kg, day.unit_system).toFixed(1)}
                <span className="text-sm font-medium text-slate-400 ml-0.5">{unitLabel}</span>
              </span>
              {day.weight.delta_prev_kg !== null && (
                <span
                  className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                    day.weight.delta_prev_kg <= 0
                      ? "bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300"
                      : "bg-amber-50 dark:bg-amber-950/50 text-amber-700 dark:text-amber-300"
                  }`}
                >
                  {day.weight.delta_prev_kg > 0 ? "+" : ""}
                  {displayWeight(day.weight.delta_prev_kg, day.unit_system).toFixed(1)}
                </span>
              )}
            </div>
          ) : (
            <button
              type="button"
              onClick={onGoToAdd}
              className="mt-1 text-xs font-semibold text-emerald-600 dark:text-emerald-400"
            >
              + Log weight
            </button>
          )}
        </div>
        <WeightSparkline points={day.weight.recent_points} />
      </section>

      {/* 3. Key Nutrients, Daily Dozen & Habits */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 shadow-sm p-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            Nutrients, Daily Dozen &amp; Habits
          </h2>
          <button
            type="button"
            onClick={() => setShowNutrients((v) => !v)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-600 dark:text-emerald-400"
          >
            {showNutrients ? "Hide" : "Show"}
            {showNutrients ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        </div>

        {showNutrients && (
          <div className="mt-3.5 space-y-4">
            {/* Key Micronutrients */}
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Key Micronutrients
              </div>
              <div className="grid grid-cols-5 gap-1.5">
                {micros.map((m) => {
                  const pct = m.tgt > 0 ? Math.min(100, Math.round((m.val / m.tgt) * 100)) : 0;
                  return (
                    <div
                      key={m.label}
                      className="rounded-2xl bg-slate-50 dark:bg-slate-800/70 p-2 text-center"
                    >
                      <div className="text-[10px] font-semibold text-slate-500 dark:text-slate-400 truncate">
                        {m.label}
                      </div>
                      <div className="text-xs font-bold text-slate-900 dark:text-white mt-0.5 tabular-nums">
                        {pct}%
                      </div>
                      <div className="mt-1 h-1 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                        <div
                          className={`h-full rounded-full ${
                            pct >= 80 ? "bg-emerald-500" : pct >= 40 ? "bg-amber-400" : "bg-slate-400"
                          }`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Daily Dozen */}
            {day.enable_daily_dozen && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Daily Dozen
                  </span>
                  <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300">
                    {day.daily_dozen_score} / {day.daily_dozen_max}
                  </span>
                </div>
                <div className="grid grid-cols-4 gap-1.5">
                  {day.daily_dozen.map((item) => {
                    const hit = item.servings >= item.target;
                    const partial = item.servings > 0 && !hit;
                    return (
                      <div
                        key={item.key}
                        className={`rounded-2xl px-2 py-1.5 text-center border text-[11px] transition-colors ${
                          hit
                            ? "bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200"
                            : partial
                              ? "bg-amber-50/70 dark:bg-amber-950/30 border-amber-200/70 dark:border-amber-900 text-amber-800 dark:text-amber-200"
                              : "bg-slate-50 dark:bg-slate-800/50 border-transparent text-slate-500 dark:text-slate-400"
                        }`}
                      >
                        <div className="text-sm leading-none mb-0.5">{item.icon}</div>
                        <div className="font-semibold truncate">{item.label}</div>
                        <div className="text-[10px] opacity-80 tabular-nums">
                          {item.servings}/{item.target}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Quick Habit Chips */}
            {day.habits.length > 0 && (
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
                  Supplements, Water &amp; Habits
                </div>
                <div className="flex flex-wrap gap-2">
                  {day.habits.map(({ habit, completed }) => (
                    <button
                      key={habit.key}
                      type="button"
                      onClick={() => onToggleHabit(habit.key, !completed)}
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold border transition-all active:scale-95 ${
                        completed
                          ? "bg-emerald-600 border-emerald-600 text-white shadow-xs"
                          : "bg-slate-50 dark:bg-slate-800/70 border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200"
                      }`}
                    >
                      <span>{habit.icon}</span>
                      <span>{habit.label}</span>
                      {completed && <Check className="w-3.5 h-3.5" />}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </section>

      {/* 4. Meals Today */}
      <section className="space-y-2.5">
        <div className="flex items-center justify-between px-1">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <span>Meals Today</span>
            <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">
              {Math.round(day.totals.calories)} kcal
            </span>
          </h2>
          {day.meals.length > 0 && (
            <button
              type="button"
              onClick={toggleAllMeals}
              className="text-xs font-semibold text-slate-500 dark:text-slate-400"
            >
              {allExpanded ? "Collapse all" : "Expand all"}
            </button>
          )}
        </div>

        {day.meals.length === 0 ? (
          <div className="rounded-3xl bg-white dark:bg-slate-900 border border-dashed border-slate-300 dark:border-slate-700 p-8 text-center">
            <Utensils className="w-8 h-8 text-slate-300 dark:text-slate-600 mx-auto mb-2" />
            <p className="text-sm font-semibold text-slate-700 dark:text-slate-200">
              No meals logged yet
            </p>
            <p className="text-xs text-slate-400 mt-1">
              Describe what you ate or snap a photo to analyze with AI.
            </p>
            <button
              type="button"
              onClick={onGoToAdd}
              className="mt-4 px-4 py-2 rounded-2xl bg-emerald-600 text-white text-xs font-semibold shadow-sm"
            >
              + Log First Meal
            </button>
          </div>
        ) : (
          <div className="space-y-2.5">
            {day.meals.map((meal) => {
              const open = !!expandedMeals[meal.id];
              return (
                <div
                  key={meal.id}
                  className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 shadow-xs overflow-hidden"
                >
                  <button
                    type="button"
                    onClick={() =>
                      setExpandedMeals((prev) => ({ ...prev, [meal.id]: !prev[meal.id] }))
                    }
                    className="w-full p-4 flex items-center justify-between text-left gap-3"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2 text-[11px] font-semibold text-slate-400">
                        <span className="uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
                          {meal.category}
                        </span>
                        <span>·</span>
                        <span>{meal.logged_time}</span>
                      </div>
                      <div className="font-bold text-sm text-slate-900 dark:text-white truncate mt-0.5">
                        {meal.title}
                      </div>
                      <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5 tabular-nums">
                        P {Math.round(meal.totals.protein_g)}g · C{" "}
                        {Math.round(meal.totals.carbs_g)}g · F {Math.round(meal.totals.fat_g)}g ·
                        Fiber {Math.round(meal.totals.fiber_g)}g
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="text-sm font-extrabold text-slate-900 dark:text-white tabular-nums">
                        {Math.round(meal.totals.calories)}
                        <span className="text-[11px] font-medium text-slate-400 ml-0.5">kcal</span>
                      </span>
                      {open ? (
                        <ChevronUp className="w-4 h-4 text-slate-400" />
                      ) : (
                        <ChevronDown className="w-4 h-4 text-slate-400" />
                      )}
                    </div>
                  </button>

                  {open && (
                    <div className="px-4 pb-4 pt-1 border-t border-slate-100 dark:border-slate-800 space-y-3">
                      {meal.items.length > 0 && (
                        <div className="space-y-1.5">
                          {meal.items.map((item, idx) => (
                            <div
                              key={`${item.name}-${idx}`}
                              className="flex items-center justify-between text-xs bg-slate-50 dark:bg-slate-800/60 rounded-xl px-3 py-2"
                            >
                              <div className="min-w-0 pr-2">
                                <div className="font-semibold text-slate-800 dark:text-slate-100 truncate">
                                  {item.name}
                                </div>
                                <div className="text-[11px] text-slate-400">{item.portion}</div>
                              </div>
                              <span className="font-bold text-slate-700 dark:text-slate-200 tabular-nums shrink-0">
                                {Math.round(item.nutrients.calories)} kcal
                              </span>
                            </div>
                          ))}
                        </div>
                      )}

                      {meal.ai_assumptions && (
                        <p className="text-[11px] text-slate-500 dark:text-slate-400 bg-emerald-50/60 dark:bg-emerald-950/30 rounded-xl px-3 py-2">
                          <strong className="text-emerald-700 dark:text-emerald-300">
                            AI notes:
                          </strong>{" "}
                          {meal.ai_assumptions}
                        </p>
                      )}

                      <div className="flex items-center justify-end gap-2 pt-1">
                        <button
                          type="button"
                          onClick={() => onFixMeal(meal)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold text-slate-700 dark:text-slate-200"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                          AI Fix
                        </button>
                        {confirmDeleteId === meal.id ? (
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              onClick={async () => {
                                setConfirmDeleteId(null);
                                await onDeleteMeal(meal.id);
                              }}
                              className="px-3 py-1.5 rounded-xl bg-rose-600 text-white text-xs font-semibold"
                            >
                              Confirm Delete
                            </button>
                            <button
                              type="button"
                              onClick={() => setConfirmDeleteId(null)}
                              className="px-2.5 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold text-slate-500"
                            >
                              Cancel
                            </button>
                          </div>
                        ) : (
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteId(meal.id)}
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 text-xs font-semibold text-rose-600 dark:text-rose-400"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                            Delete
                          </button>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
