import { describe, expect, it } from "vitest";
import { bandText, capitalise, confidenceText, formatMoney, routineSummary } from "./format";
import type { RoutineStep, Tip } from "./types";

describe("formatMoney", () => {
  it("turns kobo into naira", () => {
    expect(formatMoney(650000)).toMatch(/6,500\.00/);
    expect(formatMoney(650000)).toContain("₦");
  });

  it("keeps whole kobo exact", () => {
    expect(formatMoney(1)).toMatch(/0\.01/);
  });
});

describe("text helpers", () => {
  it("capitalises", () => {
    expect(capitalise("severe")).toBe("Severe");
    expect(bandText("mild")).toBe("Mild");
    expect(bandText(null)).toBe("");
  });

  it("explains confidence", () => {
    expect(confidenceText("declared")).toContain("You told us");
    expect(confidenceText("low")).toContain("close call");
    expect(confidenceText(null)).toBe("");
  });
});

describe("routineSummary", () => {
  it("creates a shareable routine with prices, missing steps, and personalized tips", () => {
    const routine: RoutineStep[] = [
      {
        step: "cleanser",
        required: true,
        priority: 1,
        pick: {
          code: "gentle-cleanser",
          name: "Gentle Cleanser",
          form: "Gel",
          price_kobo: 650000,
          score: 1,
          summary: "A gentle daily cleanse.",
          reasons: [],
          buy_url: "",
        },
        alternatives: [],
        note: null,
      },
      {
        step: "moisturiser",
        required: true,
        priority: 1,
        pick: null,
        alternatives: [],
        note: "No suitable option found.",
      },
    ];
    const tips: Tip[] = [
      { code: "patch-test", text: "Patch test new products.", source: "general", needs_review: false },
    ];

    const summary = routineSummary(
      routine,
      { cleanser: "Cleanser", moisturiser: "Moisturiser" },
      "NGN",
      tips,
    );

    expect(summary).toContain("Cleanser: Gentle Cleanser");
    expect(summary).toContain("₦6,500.00");
    expect(summary).toContain("Moisturiser: No suitable option found.");
    expect(summary).toContain("- Patch test new products.");
  });
});
