import { useState } from "react";
import type { Concern } from "../types";

interface Props {
  concerns: Concern[];
  selected: string[];
  onChoose: (concerns: string[]) => void;
  onBack: () => void;
}

const MAX = 3;

export default function ConcernPicker({ concerns, selected, onChoose, onBack }: Props) {
  const [chosen, setChosen] = useState<string[]>(selected);

  function toggle(code: string) {
    setChosen((current) =>
      current.includes(code)
        ? current.filter((c) => c !== code)
        : current.length < MAX
          ? [...current, code]
          : current,
    );
  }

  return (
    <section className="card">
      <h2>What would you like help with?</h2>
      <p className="muted">Choose up to {MAX}. We will ask a few questions about each.</p>

      <div className="options">
        {concerns.map((concern) => (
          <label key={concern.code} className={chosen.includes(concern.code) ? "option on" : "option"}>
            <input
              type="checkbox"
              checked={chosen.includes(concern.code)}
              onChange={() => toggle(concern.code)}
            />
            <span>
              <strong>{concern.name}</strong>
              <br />
              <span className="muted">{concern.summary}</span>
            </span>
          </label>
        ))}
      </div>

      <div className="row spread">
        <button onClick={onBack}>Back</button>
        <button className="primary" disabled={chosen.length === 0} onClick={() => onChoose(chosen)}>
          Continue
        </button>
      </div>
    </section>
  );
}
