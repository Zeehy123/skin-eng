import { useRecommendation } from "../hooks";
import { capitalise, confidenceText } from "../format";
import type { QuizRequest, SkinType } from "../types";

interface Props {
  request: QuizRequest;
  skinTypes: SkinType[];
  onChoose: (skinType: string | null) => void;
  onContinue: () => void;
  onBack: () => void;
  onRestart: () => void;
}

export default function ProfileScreen({
  request,
  skinTypes,
  onChoose,
  onContinue,
  onBack,
  onRestart,
}: Props) {
  const { data, error } = useRecommendation(true, request);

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
  if (!data) return <p aria-live="polite">Working out your skin type…</p>;

  if (data.outcome === "needs_more_answers" || !data.skin_type_info) {
    return (
      <section className="card">
        <h2>We could not tell your skin type</h2>
        <p>Too many answers were "not sure". You can choose your skin type yourself, or retake the quiz.</p>
        <label htmlFor="pick">My skin type is</label>
        <select id="pick" defaultValue="" onChange={(e) => onChoose(e.target.value || null)}>
          <option value="">Choose…</option>
          {skinTypes.map((type) => (
            <option key={type.code} value={type.code}>
              {type.name}
            </option>
          ))}
        </select>
        <div className="row spread">
          <button onClick={onRestart}>Retake the quiz</button>
        </div>
      </section>
    );
  }

  const info = data.skin_type_info;
  return (
    <section className="card">
      <p className="muted">Your skin type</p>
      <h2>
        {info.name}
        {data.sensitive && <span className="chip">Sensitive</span>}
      </h2>
      <p>{info.description}</p>
      <p className="muted">{confidenceText(data.confidence)}</p>
      {data.runner_up_name && data.runner_up && (
        <p>
          It could also be <strong>{data.runner_up_name}</strong>.{" "}
          <button className="link" onClick={() => onChoose(data.runner_up)}>
            Use {data.runner_up_name.toLowerCase()} instead
          </button>
        </p>
      )}
      {data.sensitive && (
        <p className="note">
          Your skin reacts easily, so we will avoid fragrance, harsh scrubs and strong acids where we
          can.
        </p>
      )}

      <label htmlFor="override">Not right? Choose your skin type</label>
      <select
        id="override"
        value={request.declared_skin_type ?? ""}
        onChange={(e) => onChoose(e.target.value || null)}
      >
        <option value="">{capitalise(info.name)} (from the quiz)</option>
        {skinTypes.map((type) => (
          <option key={type.code} value={type.code}>
            {type.name}
          </option>
        ))}
      </select>

      <div className="row spread">
        <button onClick={onBack}>Back</button>
        <button className="primary" onClick={onContinue}>
          Continue
        </button>
      </div>
    </section>
  );
}
