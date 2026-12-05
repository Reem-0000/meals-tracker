import React, { useEffect, useState } from "react";
import { LogOut, Plus, Save, Sparkles, Trash2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api, ApiError } from "../lib/api";
import type {
  CustomHabit,
  HabitKind,
  NutritionTargets,
  ProfileResponse,
  SavedFood,
} from "../types/api";

interface ProfileTabProps {
  onProfileSaved: () => Promise<void>;
}

const TARGET_FIELDS: readonly [keyof NutritionTargets, string][] = [
  ["calories", "Calories (kcal)"],
  ["protein_g", "Protein (g)"],
  ["carbs_g", "Carbs (g)"],
  ["fat_g", "Fat (g)"],
  ["fiber_g", "Fiber (g)"],
  ["iron_mg", "Iron (mg)"],
  ["calcium_mg", "Calcium (mg)"],
  ["vitamin_c_mg", "Vitamin C (mg)"],
  ["vitamin_d_ug", "Vitamin D (µg)"],
  ["vitamin_b12_ug", "Vitamin B12 (µg)"],
  ["water_glasses", "Water (glasses)"],
];

function targetsToDraft(t: NutritionTargets): Record<keyof NutritionTargets, string> {
  return {
    calories: String(t.calories),
    protein_g: String(t.protein_g),
    carbs_g: String(t.carbs_g),
    fat_g: String(t.fat_g),
    fiber_g: String(t.fiber_g),
    iron_mg: String(t.iron_mg),
    calcium_mg: String(t.calcium_mg),
    vitamin_c_mg: String(t.vitamin_c_mg),
    vitamin_d_ug: String(t.vitamin_d_ug),
    vitamin_b12_ug: String(t.vitamin_b12_ug),
    water_glasses: String(t.water_glasses),
  };
}

export function ProfileTab({ onProfileSaved }: ProfileTabProps) {
  const { user, authConfig, logout } = useAuth();
  const [profile, setProfile] = useState<ProfileResponse | null>(null);
  const [targetDraft, setTargetDraft] = useState<Record<keyof NutritionTargets, string> | null>(
    null
  );
  const [loadError, setLoadError] = useState("");
  const [saveError, setSaveError] = useState("");
  const [saving, setSaving] = useState(false);
  const [savedToast, setSavedToast] = useState("");

  const [newFoodName, setNewFoodName] = useState("");
  const [newFoodCal, setNewFoodCal] = useState("");
  const [newFoodPro, setNewFoodPro] = useState("");

  const [newHabitLabel, setNewHabitLabel] = useState("");
  const [newHabitIcon, setNewHabitIcon] = useState("💊");
  const [newHabitKind, setNewHabitKind] = useState<HabitKind>("supplement");

  useEffect(() => {
    api
      .getProfile()
      .then((p) => {
        setProfile(p);
        setTargetDraft(targetsToDraft(p.targets));
      })
      .catch((err) => {
        setLoadError(err instanceof ApiError ? err.message : "Failed to load profile.");
      });
  }, []);

  if (loadError) {
    return (
      <div className="rounded-3xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 p-5 text-center text-xs text-rose-600 dark:text-rose-300">
        {loadError}
      </div>
    );
  }

  if (!profile || !targetDraft) {
    return (
      <div className="rounded-3xl bg-white dark:bg-slate-900 p-6 text-center text-xs text-slate-400">
        Loading profile...
      </div>
    );
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!profile || !targetDraft) return;
    setSaving(true);
    setSaveError("");

    const parsedTargets: NutritionTargets = {
      calories: Number(targetDraft.calories),
      protein_g: Number(targetDraft.protein_g),
      carbs_g: Number(targetDraft.carbs_g),
      fat_g: Number(targetDraft.fat_g),
      fiber_g: Number(targetDraft.fiber_g),
      iron_mg: Number(targetDraft.iron_mg),
      calcium_mg: Number(targetDraft.calcium_mg),
      vitamin_c_mg: Number(targetDraft.vitamin_c_mg),
      vitamin_d_ug: Number(targetDraft.vitamin_d_ug),
      vitamin_b12_ug: Number(targetDraft.vitamin_b12_ug),
      water_glasses: Math.round(Number(targetDraft.water_glasses)),
    };

    try {
      const updated = await api.updateProfile({
        ...profile,
        targets: parsedTargets,
      });
      setProfile(updated);
      setTargetDraft(targetsToDraft(updated.targets));
      await onProfileSaved();
      setSavedToast("Profile saved!");
      setTimeout(() => setSavedToast(""), 2000);
    } catch (err) {
      setSaveError(err instanceof ApiError ? err.message : "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  }

  function addSavedFood() {
    if (!profile || !newFoodName.trim()) return;
    const item: SavedFood = {
      name: newFoodName.trim(),
      serving: "1 serving",
      calories: Number(newFoodCal) || 0,
      protein_g: Number(newFoodPro) || 0,
      carbs_g: 0,
      fat_g: 0,
      fiber_g: 0,
      notes: "",
    };
    setProfile({ ...profile, saved_foods: [...profile.saved_foods, item] });
    setNewFoodName("");
    setNewFoodCal("");
    setNewFoodPro("");
  }

  function addHabit() {
    if (!profile || !newHabitLabel.trim()) return;
    const slug = newHabitLabel
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_|_$/g, "")
      .slice(0, 32);
    if (!slug || profile.habits.some((h) => h.key === slug)) return;
    const habit: CustomHabit = {
      key: slug,
      label: newHabitLabel.trim(),
      icon: newHabitIcon.trim() || "💊",
      kind: newHabitKind,
    };
    setProfile({ ...profile, habits: [...profile.habits, habit] });
    setNewHabitLabel("");
  }

  return (
    <form onSubmit={handleSave} className="space-y-4">
      {/* Account & AI Status */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <div className="font-bold text-base text-slate-900 dark:text-white">
              {profile.display_name || user?.display_name}
            </div>
            <div className="text-xs text-slate-400">{user?.email}</div>
            <div className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300">
              <Sparkles className="w-3 h-3" />
              AI Engine: {authConfig.ai_provider.toUpperCase()}
            </div>
          </div>
          <button
            type="button"
            onClick={logout}
            className="px-3 py-2 rounded-2xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold text-slate-600 dark:text-slate-300 inline-flex items-center gap-1.5"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>

        <div className="grid grid-cols-2 gap-2.5 pt-2 border-t border-slate-100 dark:border-slate-800">
          <label className="block">
            <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
              Display Name
            </span>
            <input
              type="text"
              required
              value={profile.display_name}
              onChange={(e) => setProfile({ ...profile, display_name: e.target.value })}
              className="mt-1 w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-semibold"
            />
          </label>
          <label className="block">
            <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
              Weight Units
            </span>
            <select
              value={profile.unit_system}
              onChange={(e) =>
                setProfile({
                  ...profile,
                  unit_system: e.target.value as "metric" | "imperial",
                })
              }
              className="mt-1 w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-semibold"
            >
              <option value="metric">Metric (kg)</option>
              <option value="imperial">Imperial (lb)</option>
            </select>
          </label>
        </div>
      </section>

      {/* Daily Targets (all 11 fields) */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-3">
        <h2 className="text-sm font-bold text-slate-900 dark:text-white">Daily Targets</h2>
        <div className="grid grid-cols-2 gap-2.5">
          {TARGET_FIELDS.map(([field, label]) => (
            <label key={field} className="block">
              <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                {label}
              </span>
              <input
                type="number"
                step="any"
                value={targetDraft[field]}
                onChange={(e) =>
                  setTargetDraft((prev) => (prev ? { ...prev, [field]: e.target.value } : prev))
                }
                className="mt-1 w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm font-semibold tabular-nums"
              />
            </label>
          ))}
        </div>

        <label className="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-slate-800">
          <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">
            Track Dr. Greger&apos;s Daily Dozen
          </span>
          <input
            type="checkbox"
            checked={profile.enable_daily_dozen}
            onChange={(e) => setProfile({ ...profile, enable_daily_dozen: e.target.checked })}
            className="w-5 h-5 accent-emerald-600 rounded"
          />
        </label>
      </section>

      {/* Custom 1-Click Habits */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-3">
        <h2 className="text-sm font-bold text-slate-900 dark:text-white">
          1-Click Habits &amp; Supplements
        </h2>
        <div className="space-y-1.5">
          {profile.habits.map((h) => (
            <div
              key={h.key}
              className="flex items-center justify-between text-xs bg-slate-50 dark:bg-slate-800/70 px-3 py-2 rounded-xl"
            >
              <div className="flex items-center gap-2">
                <span>{h.icon}</span>
                <span className="font-semibold text-slate-800 dark:text-slate-100">{h.label}</span>
                <span className="text-[10px] uppercase text-slate-400">{h.kind}</span>
              </div>
              <button
                type="button"
                aria-label={`Remove ${h.label}`}
                onClick={() =>
                  setProfile({
                    ...profile,
                    habits: profile.habits.filter((item) => item.key !== h.key),
                  })
                }
                className="text-rose-500 p-1"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-12 gap-1.5">
          <input
            type="text"
            maxLength={4}
            placeholder="💊"
            value={newHabitIcon}
            onChange={(e) => setNewHabitIcon(e.target.value)}
            className="col-span-2 text-center px-1 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
          />
          <input
            type="text"
            placeholder="Habit name"
            value={newHabitLabel}
            onChange={(e) => setNewHabitLabel(e.target.value)}
            className="col-span-5 px-2.5 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
          />
          <select
            value={newHabitKind}
            onChange={(e) => setNewHabitKind(e.target.value as HabitKind)}
            className="col-span-3 px-2 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
          >
            <option value="supplement">Supp</option>
            <option value="water">Water</option>
            <option value="sport">Sport</option>
            <option value="custom">Custom</option>
          </select>
          <button
            type="button"
            aria-label="Add habit"
            onClick={addHabit}
            className="col-span-2 rounded-xl bg-slate-900 dark:bg-emerald-600 text-white flex items-center justify-center"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>
      </section>

      {/* Dietary Preferences & Goal */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-3">
        <h2 className="text-sm font-bold text-slate-900 dark:text-white">AI Context</h2>
        <label className="block">
          <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
            Dietary preferences / restrictions
          </span>
          <input
            type="text"
            placeholder="e.g., Vegetarian, high protein, dairy-free"
            value={profile.dietary_preferences}
            onChange={(e) => setProfile({ ...profile, dietary_preferences: e.target.value })}
            className="mt-1 w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
          />
        </label>
        <label className="block">
          <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
            Goal summary
          </span>
          <input
            type="text"
            placeholder="e.g., Maintain muscle, boost iron & fiber"
            value={profile.goal_summary}
            onChange={(e) => setProfile({ ...profile, goal_summary: e.target.value })}
            className="mt-1 w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
          />
        </label>
      </section>

      {/* Saved Favorite Foods */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-3">
        <h2 className="text-sm font-bold text-slate-900 dark:text-white">
          Saved Foods &amp; Brands
        </h2>
        <div className="space-y-1.5">
          {profile.saved_foods.map((food, idx) => (
            <div
              key={`${food.name}-${idx}`}
              className="flex items-center justify-between text-xs bg-slate-50 dark:bg-slate-800/70 px-3 py-2 rounded-xl"
            >
              <div>
                <span className="font-semibold text-slate-800 dark:text-slate-100">
                  {food.name}
                </span>
                <span className="text-slate-400 ml-2">
                  {food.calories} kcal · {food.protein_g}g P
                </span>
              </div>
              <button
                type="button"
                aria-label={`Remove ${food.name}`}
                onClick={() =>
                  setProfile({
                    ...profile,
                    saved_foods: profile.saved_foods.filter((_, i) => i !== idx),
                  })
                }
                className="text-rose-500 p-1"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-12 gap-1.5">
          <input
            type="text"
            placeholder="Food name"
            value={newFoodName}
            onChange={(e) => setNewFoodName(e.target.value)}
            className="col-span-6 px-2.5 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
          />
          <input
            type="number"
            placeholder="kcal"
            value={newFoodCal}
            onChange={(e) => setNewFoodCal(e.target.value)}
            className="col-span-2 px-2 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
          />
          <input
            type="number"
            placeholder="P(g)"
            value={newFoodPro}
            onChange={(e) => setNewFoodPro(e.target.value)}
            className="col-span-2 px-2 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
          />
          <button
            type="button"
            aria-label="Add saved food"
            onClick={addSavedFood}
            className="col-span-2 rounded-xl bg-slate-900 dark:bg-emerald-600 text-white flex items-center justify-center"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>
      </section>

      {saveError && (
        <div className="rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 px-4 py-3 text-xs font-medium text-rose-600 dark:text-rose-300">
          {saveError}
        </div>
      )}

      <button
        type="submit"
        disabled={saving}
        className="w-full py-3.5 rounded-2xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-sm shadow-lg shadow-emerald-600/20 flex items-center justify-center gap-2"
      >
        <Save className="w-4 h-4" />
        {saving ? "Saving..." : savedToast || "Save Changes"}
      </button>
    </form>
  );
}
