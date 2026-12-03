import { PlusCircle, Sparkles, User, UtensilsCrossed } from "lucide-react";

export type TabKey = "today" | "add" | "insights" | "profile";

interface BottomNavProps {
  activeTab: TabKey;
  onChange: (tab: TabKey) => void;
}

const ITEMS: { key: TabKey; label: string; icon: typeof UtensilsCrossed }[] = [
  { key: "today", label: "Today", icon: UtensilsCrossed },
  { key: "add", label: "Add", icon: PlusCircle },
  { key: "insights", label: "Insights", icon: Sparkles },
  { key: "profile", label: "Profile", icon: User },
];

export function BottomNav({ activeTab, onChange }: BottomNavProps) {
  return (
    <nav
      aria-label="Main navigation"
      className="fixed bottom-0 inset-x-0 z-30 backdrop-blur-2xl bg-white/85 dark:bg-slate-950/85 border-t border-slate-200/70 dark:border-slate-800/80"
      style={{ paddingBottom: "var(--safe-bottom)" }}
    >
      <div className="max-w-lg mx-auto grid grid-cols-4 h-16 px-2">
        {ITEMS.map(({ key, label, icon: Icon }) => {
          const active = activeTab === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => onChange(key)}
              className={`flex flex-col items-center justify-center gap-0.5 transition-colors ${
                active
                  ? "text-emerald-600 dark:text-emerald-400"
                  : "text-slate-400 dark:text-slate-500 hover:text-slate-700 dark:hover:text-slate-300"
              }`}
            >
              <div
                className={`px-3 py-1 rounded-full transition-all ${
                  active ? "bg-emerald-500/12 dark:bg-emerald-500/18" : ""
                }`}
              >
                <Icon className="w-5 h-5" strokeWidth={active ? 2.4 : 2} />
              </div>
              <span className="text-[11px] font-semibold">{label}</span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}
