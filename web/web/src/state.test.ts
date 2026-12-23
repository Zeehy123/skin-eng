import { describe, expect, it } from "vitest";
import { initialState, reducer, type Action, type State } from "./state";

function run(actions: Action[], from: State = initialState): State {
  return actions.reduce(reducer, from);
}

describe("quiz state", () => {
  it("starts on the welcome screen", () => {
    expect(initialState.stage).toBe("welcome");
  });

  it("starting remembers a declared skin type", () => {
    const state = run([{ type: "start", declaredSkinType: "dry" }]);
    expect(state.stage).toBe("basics");
    expect(state.declaredSkinType).toBe("dry");
  });

  it("records answers in order, including skipped ones", () => {
    const state = run([
      { type: "start", declaredSkinType: null },
      { type: "answer", code: "pf1", options: [] },
      { type: "answer", code: "st1", options: ["st1a"] },
    ]);
    expect(state.answers).toEqual({ pf1: [], st1: ["st1a"] });
    expect(state.history.map((h) => h.code)).toEqual(["pf1", "st1"]);
  });

  it("ignores answers outside a question stage", () => {
    const state = run([{ type: "answer", code: "st1", options: ["st1a"] }]);
    expect(state.answers).toEqual({});
  });

  it("goes back one answer at a time and then to the start", () => {
    let state = run([
      { type: "start", declaredSkinType: "oily" },
      { type: "answer", code: "pf1", options: [] },
    ]);
    state = reducer(state, { type: "back" });
    expect(state.answers).toEqual({});
    expect(state.stage).toBe("basics");
    state = reducer(state, { type: "back" });
    expect(state.stage).toBe("welcome");
    expect(state.declaredSkinType).toBeNull();
  });

  it("walks the whole journey", () => {
    const state = run([
      { type: "start", declaredSkinType: null },
      { type: "answer", code: "st1", options: ["st1a"] },
      { type: "basicsDone" },
      { type: "continueToConcerns" },
      { type: "chooseConcerns", concerns: ["dehydration"] },
      { type: "answer", code: "dh1", options: ["dh1b"] },
      { type: "followupsDone" },
    ]);
    expect(state.stage).toBe("result");
    expect(state.concerns).toEqual(["dehydration"]);
  });

  it("back from the first follow-up question returns to the concern picker", () => {
    const state = run([
      { type: "start", declaredSkinType: null },
      { type: "answer", code: "st1", options: ["st1a"] },
      { type: "basicsDone" },
      { type: "continueToConcerns" },
      { type: "chooseConcerns", concerns: ["dehydration"] },
      { type: "back" },
    ]);
    expect(state.stage).toBe("concerns");
    expect(state.answers).toEqual({ st1: ["st1a"] });
  });

  it("back from the result reopens the last follow-up question", () => {
    const state = run([
      { type: "start", declaredSkinType: null },
      { type: "basicsDone" },
      { type: "continueToConcerns" },
      { type: "chooseConcerns", concerns: ["dehydration"] },
      { type: "answer", code: "dh1", options: ["dh1b"] },
      { type: "followupsDone" },
      { type: "back" },
    ]);
    expect(state.stage).toBe("followups");
    expect(state.answers).toEqual({});
  });

  it("restart clears everything", () => {
    const state = run([
      { type: "start", declaredSkinType: "dry" },
      { type: "answer", code: "pf1", options: [] },
      { type: "restart" },
    ]);
    expect(state).toEqual(initialState);
  });
});
