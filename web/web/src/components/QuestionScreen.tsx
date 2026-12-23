import { useState } from "react";
import type { Option, Progress, Question } from "../types";

interface Props {
  question: Question;
  progress: Progress;
  onAnswer: (options: string[]) => void;
  onBack: () => void;
}

export default function QuestionScreen({ question, progress, onAnswer, onBack }: Props) {
  const [selected, setSelected] = useState<string[]>([]);
  const multi = question.type === "multi";

  function toggle(option: Option) {
    if (!multi) return setSelected([option.code]);
    setSelected((current) => {
      if (current.includes(option.code)) return current.filter((c) => c !== option.code);
      // "Not sure" cannot be combined with real answers, so choosing one clears the others.
      const notSure = new Set(question.options.filter((o) => o.not_sure).map((o) => o.code));
      return option.not_sure
        ? [option.code]
        : [...current.filter((c) => !notSure.has(c)), option.code];
    });
  }

  const percent = progress.total ? Math.round((progress.answered / progress.total) * 100) : 0;

  return (
    <section className="card">
      <div
        className="progress"
        role="progressbar"
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Quiz progress"
      >
        <div style={{ width: `${percent}%` }} />
      </div>

      <fieldset>
        <legend>{question.text}</legend>
        {question.help && <p className="muted">{question.help}</p>}
        {question.sensitive && question.purpose && <p className="note">{question.purpose}</p>}
        {multi && <p className="muted">Choose all that apply.</p>}

        <div className="options">
          {question.options.map((option) => (
            <label key={option.code} className={selected.includes(option.code) ? "option on" : "option"}>
              <input
                type={multi ? "checkbox" : "radio"}
                name={question.code}
                checked={selected.includes(option.code)}
                onChange={() => toggle(option)}
              />
              <span>{option.text}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="row spread">
        <button onClick={onBack}>Back</button>
        <div className="row">
          {question.optional && <button onClick={() => onAnswer([])}>Skip</button>}
          <button className="primary" disabled={selected.length === 0} onClick={() => onAnswer(selected)}>
            Continue
          </button>
        </div>
      </div>
    </section>
  );
}
