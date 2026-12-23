import type { Answers } from "./types";

export type Stage =
  | "welcome"
  | "basics" // profile and skin-type questions
  | "profile" // "here is your skin type"
  | "concerns" // pick what bothers you
  | "followups" // questions about each concern
  | "result";

export interface HistoryItem {
  code: string;
  stage: "basics" | "followups";
}

export interface State {
  stage: Stage;
  answers: Answers;
  history: HistoryItem[];
  concerns: string[];
  declaredSkinType: string | null;
}

export const initialState: State = {
  stage: "welcome",
  answers: {},
  history: [],
  concerns: [],
  declaredSkinType: null,
};

export type Action =
  | { type: "start"; declaredSkinType: string | null }
  | { type: "answer"; code: string; options: string[] }
  | { type: "basicsDone" }
  | { type: "setSkinType"; value: string | null }
  | { type: "continueToConcerns" }
  | { type: "chooseConcerns"; concerns: string[] }
  | { type: "followupsDone" }
  | { type: "back" }
  | { type: "restart" };

function withoutLastAnswer(state: State): State {
  const last = state.history[state.history.length - 1];
  if (!last) return state;
  const answers = { ...state.answers };
  delete answers[last.code];
  return { ...state, answers, history: state.history.slice(0, -1) };
}

export function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "start":
      return { ...initialState, stage: "basics", declaredSkinType: action.declaredSkinType };

    case "answer": {
      if (state.stage !== "basics" && state.stage !== "followups") return state;
      return {
        ...state,
        answers: { ...state.answers, [action.code]: action.options },
        history: [...state.history, { code: action.code, stage: state.stage }],
      };
    }

    case "basicsDone":
      return state.stage === "basics" ? { ...state, stage: "profile" } : state;

    case "setSkinType":
      return { ...state, declaredSkinType: action.value };

    case "continueToConcerns":
      return { ...state, stage: "concerns" };

    case "chooseConcerns":
      return { ...state, stage: "followups", concerns: action.concerns };

    case "followupsDone":
      return state.stage === "followups" ? { ...state, stage: "result" } : state;

    case "back": {
      const last = state.history[state.history.length - 1];
      switch (state.stage) {
        case "basics":
          return last ? withoutLastAnswer(state) : { ...initialState };
        case "profile":
          return last ? { ...withoutLastAnswer(state), stage: "basics" } : { ...state, stage: "basics" };
        case "concerns":
          return { ...state, stage: "profile" };
        case "followups":
          return !last || last.stage === "basics"
            ? { ...state, stage: "concerns" }
            : withoutLastAnswer(state);
        case "result":
          return !last || last.stage === "basics"
            ? { ...state, stage: "concerns" }
            : { ...withoutLastAnswer(state), stage: "followups" };
        default:
          return state;
      }
    }

    case "restart":
      return { ...initialState };
  }
}
