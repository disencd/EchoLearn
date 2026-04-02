/**
 * Shared TypeScript types for EchoLearn frontend clients.
 */

// ── Family ──────────────────────────────────────────────────────────────────

export type SubscriptionTier = "free" | "plus" | "premium";
export type MemberRole = "parent" | "child";

export interface Family {
  id: string;
  name: string;
  subscription_tier: SubscriptionTier;
  settings: Record<string, unknown>;
  members: FamilyMember[];
  pets: FamilyPet[];
  created_at: string;
}

export interface FamilyMember {
  id: string;
  family_id: string;
  name: string;
  role: MemberRole;
  date_of_birth: string;
  age: number;
  avatar_url?: string;
  voice_preference?: string;
  interests: string[];
  reading_level?: string;
  is_active: boolean;
  created_at: string;
}

export interface FamilyPet {
  id: string;
  family_id: string;
  name: string;
  type: string;
}

export interface FamilyContext {
  id: string;
  family_id: string;
  fact: string;
  added_by?: string;
  created_at: string;
}

// ── Auth ────────────────────────────────────────────────────────────────────

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

// ── Ask ─────────────────────────────────────────────────────────────────────

export interface AskRequest {
  question: string;
  member_id: string;
}

export interface AskResponse {
  answer: string;
  age_level: string;
  topic_tags: string[];
  follow_up_suggestions: string[];
  interaction_id: string;
}

export interface AskAdjustRequest {
  direction: "simpler" | "deeper";
  interaction_id: string;
}

// ── Story ───────────────────────────────────────────────────────────────────

export type StoryType = "concept" | "bedtime" | "adventure" | "history" | "moral";

export interface StoryGenerateRequest {
  member_id: string;
  topic?: string;
  type: StoryType;
}

export interface StoryResponse {
  story_id: string;
  title: string;
  text: string;
  choice_points: StoryChoicePoint[];
  age_level: string;
  topic: string;
}

export interface StoryChoicePoint {
  id: string;
  option_a: string;
  option_b: string;
  position: number;
}

// ── Quiz ────────────────────────────────────────────────────────────────────

export interface QuizStartRequest {
  member_id: string;
  topic?: string;
  num_questions?: number;
}

export interface QuizQuestion {
  id: string;
  question_text: string;
  question_type: string;
  options?: string[];
}

export interface QuizStartResponse {
  quiz_id: string;
  questions: QuizQuestion[];
}

export interface QuizAnswerResponse {
  is_correct: boolean;
  explanation: string;
  encouragement: string;
  correct_answer: string;
}

// ── Voice WebSocket ─────────────────────────────────────────────────────────

export type SessionMode = "ask" | "story" | "quiz" | "freeform";

export interface WSClientMessage {
  type: "audio_chunk" | "mode_switch" | "command";
  data?: string;
  mode?: SessionMode;
  command?: "stop" | "repeat" | "slower";
}

export interface WSServerMessage {
  type:
    | "transcription"
    | "response_text"
    | "audio_chunk"
    | "mode_changed"
    | "follow_up"
    | "error";
  text?: string;
  data?: string;
  mode?: string;
  suggestions?: string[];
  message?: string;
  is_final?: boolean;
  is_complete?: boolean;
}
