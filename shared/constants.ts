/**
 * Shared constants for EchoLearn.
 */

export const AGE_LEVELS = [
  "toddler",
  "early_child",
  "child",
  "preteen",
  "teen",
  "adult",
] as const;

export type AgeLevel = (typeof AGE_LEVELS)[number];

export const AGE_LEVEL_LABELS: Record<AgeLevel, string> = {
  toddler: "Toddler (3-5)",
  early_child: "Early Child (6-7)",
  child: "Child (8-10)",
  preteen: "Pre-teen (11-13)",
  teen: "Teen (14-17)",
  adult: "Adult (18+)",
};

export const API_BASE_URL =
  process.env.EXPO_PUBLIC_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const WS_BASE_URL = API_BASE_URL.replace(/^http/, "ws");

export const STORY_TYPES = [
  "concept",
  "bedtime",
  "adventure",
  "history",
  "moral",
] as const;

export const MASTERY_LEVELS = [
  "learning",
  "practicing",
  "confident",
  "mastered",
] as const;
