import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { api } from "../lib/api";
import { toIsoDate, todayIso } from "../lib/date";
import type { CalendarDayMarker } from "../types/api";

interface CalendarModalProps {
  open: boolean;
  selectedDate: string;
  onSelectDate: (iso: string) => void;
  onClose: () => void;
}

const WEEKDAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];

export function CalendarModal({
  open,
  selectedDate,
  onSelectDate,
  onClose,
}: CalendarModalProps) {
  const [viewYear, setViewYear] = useState(() => Number(selectedDate.slice(0, 4)));
  const [viewMonth, setViewMonth] = useState(() => Number(selectedDate.slice(5, 7)));
  const [markers, setMarkers] = useState<Record<string, CalendarDayMarker>>({});

  useEffect(() => {
    if (!open) return;
    setViewYear(Number(selectedDate.slice(0, 4)));
    setViewMonth(Number(selectedDate.slice(5, 7)));
  }, [open, selectedDate]);

  useEffect(() => {
    if (!open) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  useEffect(() => {
    if (!open) return;
    let active = true;
    api
      .getCalendarMonth(viewYear, viewMonth)
      .then((res) => {
        if (!active) return;
        const map: Record<string, CalendarDayMarker> = {};
        for (const d of res.days) map[d.log_date] = d;
        setMarkers(map);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [open, viewYear, viewMonth]);

  if (!open) return null;

  const firstDay = new Date(viewYear, viewMonth - 1, 1);
  const startOffset = (firstDay.getDay() + 6) % 7; // Monday-first
  const daysInMonth = new Date(viewYear, viewMonth, 0).getDate();
  const monthLabel = firstDay.toLocaleDateString(undefined, { month: "long", year: "numeric" });
  const today = todayIso();

  function shiftMonth(delta: number) {
    const dt = new Date(viewYear, viewMonth - 1 + delta, 1);
    setViewYear(dt.getFullYear());
    setViewMonth(dt.getMonth() + 1);
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Choose date"
      className="fixed inset-0 z-50 bg-slate-950/45 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-sm rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-5"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <button
            type="button"
            onClick={() => shiftMonth(-1)}
            className="w-9 h-9 rounded-xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center text-slate-700 dark:text-slate-200"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="font-bold text-sm text-slate-900 dark:text-white">{monthLabel}</span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => shiftMonth(1)}
              className="w-9 h-9 rounded-xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center text-slate-700 dark:text-slate-200"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={onClose}
              className="w-9 h-9 rounded-xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center text-slate-500"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="grid grid-cols-7 text-center text-[11px] font-semibold text-slate-400 mb-2">
          {WEEKDAYS.map((w) => (
            <span key={w}>{w}</span>
          ))}
        </div>

        <div className="grid grid-cols-7 gap-1">
          {Array.from({ length: startOffset }).map((_, idx) => (
            <div key={`empty-${idx}`} />
          ))}
          {Array.from({ length: daysInMonth }).map((_, idx) => {
            const dayNum = idx + 1;
            const iso = toIsoDate(new Date(viewYear, viewMonth - 1, dayNum));
            const marker = markers[iso];
            const isSelected = iso === selectedDate;
            const isToday = iso === today;

            return (
              <button
                key={iso}
                type="button"
                onClick={() => {
                  onSelectDate(iso);
                  onClose();
                }}
                className={`h-11 rounded-2xl flex flex-col items-center justify-center gap-0.5 text-xs font-semibold transition-all ${
                  isSelected
                    ? "bg-emerald-600 text-white shadow-sm shadow-emerald-600/30"
                    : isToday
                      ? "bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 ring-1 ring-emerald-500/40"
                      : "text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
                }`}
              >
                <span>{dayNum}</span>
                <div className="flex items-center gap-0.5 h-1.5">
                  {marker?.has_meals && (
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        isSelected ? "bg-white" : "bg-emerald-500"
                      }`}
                    />
                  )}
                  {marker?.has_weight && (
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        isSelected ? "bg-amber-200" : "bg-sky-500"
                      }`}
                    />
                  )}
                </div>
              </button>
            );
          })}
        </div>

        <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-3 text-[11px] text-slate-500 dark:text-slate-400">
            <span className="inline-flex items-center gap-1">
              <i className="w-2 h-2 rounded-full bg-emerald-500 inline-block" /> Meals
            </span>
            <span className="inline-flex items-center gap-1">
              <i className="w-2 h-2 rounded-full bg-sky-500 inline-block" /> Weight
            </span>
          </div>
          <button
            type="button"
            onClick={() => {
              onSelectDate(today);
              onClose();
            }}
            className="px-3 py-1.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 text-xs font-semibold"
          >
            Jump to Today
          </button>
        </div>
      </div>
    </div>
  );
}
