import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import ConcernPicker from "./components/ConcernPicker";
import ProfileScreen from "./components/ProfileScreen";
import QuestionScreen from "./components/QuestionScreen";
import ResultScreen from "./components/ResultScreen";
import Welcome from "./components/Welcome";
import type { Meta, Question } from "./types";

const noop = () => {};

const question: Question = {
  code: "st1",
  text: "How does your skin feel?",
  help: "",
  type: "single",
  optional: true,
  sensitive: true,
  purpose: "Used only to leave out unsuitable ingredients.",
  options: [
    { code: "a", text: "Tight", not_sure: false },
    { code: "b", text: "Not sure", not_sure: true },
  ],
};

const meta: Meta = {
  brand: { slug: "x", name: "Demo", currency: "NGN", store_enabled: false, buy_mode: "external", colours: {} },
  skin_types: [{ code: "dry", name: "Dry", description: "d", identify: "i" }],
  step_types: [{ code: "cleanser", name: "Cleanser" }],
  concerns: [{ code: "dehydration", name: "Dehydration", summary: "Lacks water" }],
  disclaimer: "Sample content.",
};

describe("screens render", () => {
  it("welcome", () => {
    const html = renderToString(<Welcome skinTypes={meta.skin_types} onStart={noop} />);
    expect(html).toContain("Start the quiz");
    expect(html).toContain("Dry");
  });

  it("a question, with its purpose note and a skip button", () => {
    const html = renderToString(
      <QuestionScreen question={question} progress={{ answered: 1, total: 4 }} onAnswer={noop} onBack={noop} />,
    );
    expect(html).toContain("How does your skin feel?");
    expect(html).toContain("Used only to leave out");
    expect(html).toContain("Skip");
    expect(html).toContain('aria-valuenow="25"');
  });

  it("the concern picker", () => {
    const html = renderToString(
      <ConcernPicker concerns={meta.concerns} selected={[]} onChoose={noop} onBack={noop} />,
    );
    expect(html).toContain("Dehydration");
  });

  it("the loading states of the screens that fetch", () => {
    const request = { answers: {}, concerns: [] };
    expect(
      renderToString(
        <ProfileScreen request={request} skinTypes={meta.skin_types} onChoose={noop} onContinue={noop} onBack={noop} onRestart={noop} />,
      ),
    ).toContain("Working out your skin type");
    expect(
      renderToString(<ResultScreen request={request} meta={meta} onBack={noop} onRestart={noop} />),
    ).toContain("Building your routine");
  });
});
