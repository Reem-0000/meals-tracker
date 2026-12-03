export type MealCategory = "breakfast" | "lunch" | "dinner" | "snack" | "drink" | "sport";
export type HabitKind = "supplement" | "water" | "sport" | "custom";
export type JobStatus = "queued" | "running" | "done" | "error";

export interface UserPublic {
  id: string;
  email: string;
  display_name: string;
  created_at: string;
}

export interface AuthConfig {
  invite_required: boolean;
  ai_provider: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserPublic;
}

export interface NutritionTargets {
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
  iron_mg: number;
  calcium_mg: number;
  vitamin_c_mg: number;
  vitamin_d_ug: number;
  vitamin_b12_ug: number;
  water_glasses: number;
}

export interface CustomHabit {
  key: string;
  label: string;
  icon: string;
  kind: HabitKind;
}

export interface SavedFood {
  name: string;
  serving: string;
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
  notes: string;
}

export interface ProfileResponse {
  display_name: string;
  dietary_preferences: string;
  goal_summary: string;
  enable_daily_dozen: boolean;
  unit_system: "metric" | "imperial";
  targets: NutritionTargets;
  habits: CustomHabit[];
  saved_foods: SavedFood[];
}

export interface NutrientTotals {
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
  iron_mg: number;
  calcium_mg: number;
  vitamin_c_mg: number;
  vitamin_d_ug: number;
  vitamin_b12_ug: number;
}

export interface FoodItem {
  name: string;
  portion: string;
  nutrients: NutrientTotals;
}

export interface MealResponse {
  id: string;
  log_date: string;
  logged_time: string;
  category: MealCategory;
  title: string;
  notes: string;
  items: FoodItem[];
  totals: NutrientTotals;
  daily_dozen: Record<string, number>;
  ai_assumptions: string;
  created_at: string;
}

export interface WeightPoint {
  log_date: string;
  weight_kg: number;
  note: string;
}

export interface WeightSummary {
  current_kg: number | null;
  delta_prev_kg: number | null;
  delta_7d_kg: number | null;
  recent_points: WeightPoint[];
}

export interface HabitStatusItem {
  habit: CustomHabit;
  completed: boolean;
  completed_at: string | null;
}

export interface DailyDozenItem {
  key: string;
  label: string;
  icon: string;
  servings: number;
  target: number;
}

export interface DailyInsight {
  log_date: string;
  summary: string;
  highlights: string[];
  gaps: string[];
  suggestions: string[];
  updated_at: string | null;
}

export interface DaySummary {
  log_date: string;
  unit_system: "metric" | "imperial";
  targets: NutritionTargets;
  totals: NutrientTotals;
  enable_daily_dozen: boolean;
  daily_dozen: DailyDozenItem[];
  daily_dozen_score: number;
  daily_dozen_max: number;
  habits: HabitStatusItem[];
  weight: WeightSummary;
  meals: MealResponse[];
  insight: DailyInsight | null;
}

export interface CalendarDayMarker {
  log_date: string;
  has_meals: boolean;
  has_weight: boolean;
  calories: number;
}

export interface CalendarMonthResponse {
  year: number;
  month: number;
  days: CalendarDayMarker[];
}

export interface PhotoAttachment {
  filename: string;
  data_url: string;
}

export interface AnalysisJobResponse {
  job_id: string;
  log_date: string;
  status: JobStatus;
  reply: string;
  error: string;
  meal: MealResponse | null;
}
