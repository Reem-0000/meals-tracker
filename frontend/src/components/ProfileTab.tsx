import React, { useEffect, useState } from "react";
import { LogOut, Plus, Save, Sparkles, Trash2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type { ProfileResponse, SavedFood } from "../types/api";

interface ProfileTabProps {
  onProfileSaved: () => Promise<void>;
}

export function ProfileTab({ onProfileSaved }: ProfileTabProps) {
  const { user, authConfig, logout } = useAuth();
  const [profile, setProfile] = useState<ProfileResponse | null>(null);
  const [saving, setSaving] = useState(false);
  const [savedToast, setSavedToast] = useState("");

  const [newFoodName, setNewFoodName] = useState("");
  const [newFoodCal, setNewFoodCal] = useState("");
  const [newFoodPro, setNewFoodPro] = useState("");

  useEffect(() => {
    api.getProfile().then(setProfile).catch(() => {});
  }, []);

  if (!profile) {
    return (
      <div className="rounded-3xl bg-white dark:bg-slate-900 p-6 text-center text-xs text-slate-400">
        Loading profile...
      </div>
    );
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!profile) return;
    setSaving(true);
    try {
      const updated = await api.updateProfile(profile);
      setProfile(updated);
      await onProfileSaved();
      setSavedToast("Profile saved!");
      setTimeout(() => setSavedToast(""), 2000);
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

  return (
    <form onSubmit={handleSave} className="space-y-4">
      {/* Account & AI Status */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 flex items-center justify-between">
        <div>
          <div className="font-bold text-base text-slate-900 dark:text-white">
            {user?.display_name}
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
      </section>

      {/* Daily Targets */}
      <section className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/70 dark:border-slate-800 p-4 space-y-3">
        <h2 className="text-sm font-bold text-slate-900 dark:text-white">Daily Targets</h2>
        <div className="grid grid-cols-2 gap-2.5">
          {(
            [
              ["calories", "Calories (kcal)"],
              ["protein_g", "Protein (g)"],
              ["carbs_g", "Carbs (g)"],
              ["fat_g", "Fat (g)"],
              ["fiber_g", "Fiber (g)"],
              ["iron_mg", "Iron (mg)"],
            ] as const
          ).map(([field, label]) => (
            <label key={field} className="block">
              <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                {label}
              </span>
              <input
                type="number"
                value={profile.targets[field]}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    targets: { ...profile.targets, [field]: Number(e.target.value) || 0 },
                  })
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
            onClick={addSavedFood}
            className="col-span-2 rounded-xl bg-slate-900 dark:bg-emerald-600 text-white flex items-center justify-center"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>
      </section>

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
