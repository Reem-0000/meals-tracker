import { Calendar, ChevronDown, Moon, Sun } from "lucide-react";
import { formatDatePill } from "../lib/date";

interface TopBarProps {
  selectedDate: string;
  onOpenCalendar: () => void;
  dark: boolean;
  onToggleDark: () => void;
}

export function TopBar({ selectedDate, onOpenCalendar, dark, onToggleDark }: TopBarProps) {
  return (
    <header
      className="sticky top-0 z-30 backdrop-blur-xl bg-[#f4f7f5]/85 dark:bg-[#090f0c]/85 border-b border-slate-200/60 dark:border-slate-800/70"
      style={{ paddingTop: "var(--safe-top)" }}
    >
      <div className="max-w-lg mx-auto px-4 h-14 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center text-base shadow-sm shadow-emerald-500/20">
            🥗
          </div>
          <span className="font-bold text-[17px] tracking-tight text-slate-900 dark:text-white">
            Meals
          </span>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onOpenCalendar}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 shadow-xs text-xs font-semibold text-slate-800 dark:text-slate-100 active:scale-95 transition-transform"
          >
            <Calendar className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
            <span>{formatDatePill(selectedDate)}</span>
            <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
          </button>

          <button
            type="button"
            onClick={onToggleDark}
            aria-label="Toggle theme"
            className="w-8 h-8 rounded-full bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 flex items-center justify-center text-slate-600 dark:text-slate-300 active:scale-95 transition-transform"
          >
            {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>
      </div>
    </header>
  );
}
