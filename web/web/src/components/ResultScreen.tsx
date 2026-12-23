import { useState } from "react";
import { bandText, formatMoney, routineSummary } from "../format";
import { useRecommendation } from "../hooks";
import type { Meta, Pick, QuizRequest, RoutineStep } from "../types";

interface Props {
  request: QuizRequest;
  meta: Meta;
  onBack: () => void;
  onRestart: () => void;
}

export default function ResultScreen({ request, meta, onBack, onRestart }: Props) {
  const { data, error } = useRecommendation(true, request);
  const [completedSteps, setCompletedSteps] = useState<string[]>([]);
  const [copyMessage, setCopyMessage] = useState("");
  const stepNames = Object.fromEntries(meta.step_types.map((s) => [s.code, s.name]));

  if (error) {
    return (
      <section className="card">
        <p role="alert" className="error">
          {error}
        </p>
        <button onClick={onBack}>Back</button>
      </section>
    );
  }
  if (!data) return <p aria-live="polite">Building your routine…</p>;

  if (data.outcome === "refer_to_professional") {
    return (
      <section className="card alert-card">
        <h2>Please see a professional</h2>
        <p>
          Some of your answers mean a product list would not be the right advice. A doctor or
          dermatologist can look at your skin properly.
        </p>
        <ul>
          {data.referral_reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
        <div className="row spread">
          <button onClick={onBack}>Change my answers</button>
          <button onClick={onRestart}>Start over</button>
        </div>
      </section>
    );
  }

  if (data.outcome !== "recommend" || !data.skin_type_info) {
    return (
      <section className="card">
        <h2>We need a few more answers</h2>
        <div className="row spread">
          <button onClick={onBack}>Back</button>
          <button onClick={onRestart}>Start over</button>
        </div>
      </section>
    );
  }

  const routineTotal = data.routine.reduce((total, step) => total + (step.pick?.price_kobo ?? 0), 0);
  const completionPercent = data.routine.length
    ? Math.round((completedSteps.length / data.routine.length) * 100)
    : 0;
  const summary = routineSummary(data.routine, stepNames, meta.brand.currency, data.tips);

  async function copyRoutine() {
    try {
      await navigator.clipboard.writeText(summary);
      setCopyMessage("Routine copied to your clipboard.");
    } catch {
      setCopyMessage("Could not copy right now. Please try again or copy the routine manually.");
    }
  }

  return (
    <>
      <section className="card">
        <p className="eyebrow">Your skin profile</p>
        <h1>
          {data.skin_type_info.name} skin
          {data.sensitive && <span className="chip">Sensitive</span>}
        </h1>
        <div className="chips">
          {data.concern_info.map((concern) => (
            <span className="chip accent" key={concern.code}>
              {concern.name}
              {concern.band && `: ${bandText(concern.band)}`}
            </span>
          ))}
        </div>
      </section>

      <div className="routine-heading">
        <div>
          <p className="eyebrow">Made for your skin</p>
          <h2 className="section-title">Your routine</h2>
        </div>
        <button onClick={copyRoutine}>Copy routine</button>
      </div>
      <section className="card routine-summary">
        <div className="routine-summary-head">
          <div>
            <strong>Routine checklist</strong>
            <p className="muted">
              {completedSteps.length} of {data.routine.length} steps complete
            </p>
          </div>
          {data.routine.every((step) => !step.pick || step.pick.price_kobo > 0) && routineTotal > 0 && (
            <div className="routine-total">
              <span className="muted">Estimated total</span>
              <strong>{formatMoney(routineTotal, meta.brand.currency)}</strong>
            </div>
          )}
        </div>
        <div
          className="progress"
          role="progressbar"
          aria-label="Routine completion"
          aria-valuenow={completionPercent}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div style={{ width: `${completionPercent}%` }} />
        </div>
        <p className="muted small-copy">Tick off each step as you build your routine.</p>
      </section>

      <p className="muted small-copy">
        Products are suggestions to give you ideas. We do not sell them or work with these brands.
        Check the label before you buy.
      </p>

      {data.routine.map((step) => (
        <StepCard
          key={step.step}
          step={step}
          name={stepNames[step.step] ?? step.step}
          currency={meta.brand.currency}
          completed={completedSteps.includes(step.step)}
          onToggle={() =>
            setCompletedSteps((current) =>
              current.includes(step.step)
                ? current.filter((item) => item !== step.step)
                : [...current, step.step],
            )
          }
        />
      ))}
      <p className="copy-message" aria-live="polite">
        {copyMessage}
      </p>

      {data.tips.length > 0 && (
        <section className="card">
          <h2>Tips for you</h2>
          <ul className="tips">
            {data.tips.map((tip) => (
              <li key={tip.code}>
                {tip.text}
                {tip.needs_review && <span className="chip small">sample advice</span>}
              </li>
            ))}
          </ul>
        </section>
      )}

      {data.excluded.length > 0 && (
        <details className="card">
          <summary>Why were some products left out?</summary>
          <ul className="excluded">
            {data.excluded.map((item) => (
              <li key={item.code}>
                <strong>{item.name}</strong>
                <ul>
                  {item.reasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </details>
      )}

      <div className="row spread">
        <button onClick={onBack}>Change my answers</button>
        <button onClick={onRestart}>Start over</button>
      </div>
    </>
  );
}

function StepCard({
  step,
  name,
  currency,
  completed,
  onToggle,
}: {
  step: RoutineStep;
  name: string;
  currency: string;
  completed: boolean;
  onToggle: () => void;
}) {
  return (
    <section className={completed ? "card step completed" : "card step"}>
      <div className="step-heading">
        <h3 className="step-name">{name}</h3>
        <label className="step-check">
          <input
            type="checkbox"
            checked={completed}
            onChange={onToggle}
            aria-label={`Mark ${name} as ${completed ? "not complete" : "complete"}`}
          />
          <span>{completed ? "Done" : "Mark done"}</span>
        </label>
      </div>
      {step.pick ? (
        <>
          <ProductBlock pick={step.pick} currency={currency} />
          {step.alternatives.length > 0 && (
            <details>
              <summary>Similar products ({step.alternatives.length})</summary>
              {step.alternatives.map((pick) => (
                <ProductBlock key={pick.code} pick={pick} currency={currency} compact />
              ))}
            </details>
          )}
        </>
      ) : (
        <p className="muted">{step.note ?? "No product available for this step."}</p>
      )}
    </section>
  );
}

function ProductBlock({
  pick,
  currency,
  compact = false,
}: {
  pick: Pick;
  currency: string;
  compact?: boolean;
}) {
  const [open, setOpen] = useState(false);
  return (
    <div className={compact ? "product compact" : "product"}>
      {pick.image_url && (
        <img className="product-image" src={pick.image_url} alt={pick.name} loading="lazy" />
      )}
      <div className="product-head">
        <div>
          <strong>{pick.name}</strong>
          <div className="muted">{pick.form}</div>
        </div>
        {pick.price_kobo > 0 && (
          <div className="price">{formatMoney(pick.price_kobo, currency)}</div>
        )}
      </div>
      <p>{pick.summary}</p>
      {pick.reasons.length > 1 && (
        <>
          <button className="link" onClick={() => setOpen(!open)} aria-expanded={open}>
            {open ? "Hide details" : "Why this product?"}
          </button>
          {open && (
            <ul>
              {pick.reasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          )}
        </>
      )}
      {pick.buy_url && (
        <a className="button" href={pick.buy_url} target="_blank" rel="noreferrer noopener">
          View product
        </a>
      )}
    </div>
  );
}
