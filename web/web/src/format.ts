import type { RoutineStep, Tip } from "./types";

/** 650000 kobo -> "₦6,500.00". Prices are whole kobo to avoid decimal errors. */
export function formatMoney(kobo: number, currency = "NGN"): string {
  return new Intl.NumberFormat("en-NG", { style: "currency", currency }).format(kobo / 100);
}

export function routineSummary(
  routine: RoutineStep[],
  stepNames: Record<string, string>,
  currency: string,
  tips: Tip[],
): string {
  const steps = routine.map((step) => {
    const name = stepNames[step.step] ?? step.step;
    return step.pick
      ? `${name}: ${step.pick.name}${
          step.pick.price_kobo > 0 ? ` (${formatMoney(step.pick.price_kobo, currency)})` : ""
        }`
      : `${name}: ${step.note ?? "No product available"}`;
  });
  const advice = tips.map((tip) => `- ${tip.text}`);
  return ["My skincare routine", ...steps, ...(advice.length ? ["", "Tips", ...advice] : [])].join(
    "\n",
  );
}

export function capitalise(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export function confidenceText(confidence: string | null): string {
  switch (confidence) {
    case "high":
      return "We are fairly sure.";
    case "medium":
      return "We think so, but it could be close.";
    case "low":
      return "It was a close call, so please check this against how your skin feels.";
    case "declared":
      return "You told us this.";
    default:
      return "";
  }
}

export function bandText(band: string | null): string {
  return band ? capitalise(band) : "";
}
