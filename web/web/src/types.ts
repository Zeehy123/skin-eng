export interface Brand {
  slug: string;
  name: string;
  currency: string;
  store_enabled: boolean;
  buy_mode: string;
  colours: { primary?: string; accent?: string };
}

export interface SkinType {
  code: string;
  name: string;
  description: string;
  identify: string;
}

export interface Concern {
  code: string;
  name: string;
  summary: string;
}

export interface StepType {
  code: string;
  name: string;
}

export interface Meta {
  brand: Brand;
  skin_types: SkinType[];
  step_types: StepType[];
  concerns: Concern[];
  disclaimer: string;
}

export interface Option {
  code: string;
  text: string;
  not_sure: boolean;
}

export interface Question {
  code: string;
  text: string;
  help: string;
  type: "single" | "multi";
  optional: boolean;
  sensitive: boolean;
  purpose: string;
  options: Option[];
}

export interface Progress {
  answered: number;
  total: number;
}

export type NextResponse =
  | { status: "done"; progress: Progress }
  | {
      status: "question";
      quiz: string;
      kind: string;
      concern: string | null;
      question: Question;
      progress: Progress;
    };

/** Question code -> chosen option codes. An empty list means "skipped". */
export type Answers = Record<string, string[]>;

export interface QuizRequest {
  answers: Answers;
  concerns: string[];
  declared_skin_type?: string | null;
}

export interface Pick {
  code: string;
  name: string;
  form: string;
  price_kobo: number;
  image_url?: string;
  score: number;
  summary: string;
  reasons: string[];
  buy_url: string;
}

export interface RoutineStep {
  step: string;
  required: boolean;
  priority: number;
  pick: Pick | null;
  alternatives: Pick[];
  note: string | null;
}

export interface Tip {
  code: string;
  text: string;
  source: string;
  needs_review: boolean;
}

export interface Excluded {
  code: string;
  name: string;
  reasons: string[];
}

export interface ConcernInfo {
  code: string;
  name: string;
  band: string | null;
}

export interface Result {
  outcome: "recommend" | "refer_to_professional" | "needs_more_answers";
  skin_type: string | null;
  runner_up: string | null;
  runner_up_name: string | null;
  confidence: string | null;
  sensitive: boolean;
  concerns: string[];
  bands: Record<string, string>;
  flags: string[];
  template: string | null;
  routine: RoutineStep[];
  tips: Tip[];
  excluded: Excluded[];
  referral_reasons: string[];
  warnings: string[];
  skin_type_info: SkinType | null;
  concern_info: ConcernInfo[];
  disclaimer: string;
}
