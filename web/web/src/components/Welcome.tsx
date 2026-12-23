import { useState } from "react";
import type { SkinType } from "../types";

interface Props {
  skinTypes: SkinType[];
  onStart: (declaredSkinType: string | null) => void;
}

export default function Welcome({ skinTypes, onStart }: Props) {
  const [known, setKnown] = useState("");

  return (
    <section className="card welcome-card">
      <p className="eyebrow">A little more in tune with your skin</p>
      <h1>Find a routine that feels like you.</h1>
      <p>
        Answer a few short questions. We work out your skin type, then ask about what bothers you,
        and suggest a simple routine with the reason for every product.
      </p>
      <div className="welcome-details">
        <span>About 2 minutes</span>
        <span>Your answers stay private</span>
        <span>Personalized routine</span>
      </div>

      <button className="primary" onClick={() => onStart(null)}>
        Start the quiz
      </button>

      <div className="divider">or</div>

      <label htmlFor="known">I already know my skin type</label>
      <div className="row">
        <select id="known" value={known} onChange={(e) => setKnown(e.target.value)}>
          <option value="">Choose…</option>
          {skinTypes.map((type) => (
            <option key={type.code} value={type.code}>
              {type.name}
            </option>
          ))}
        </select>
        <button disabled={!known} onClick={() => onStart(known)}>
          Continue
        </button>
      </div>
    </section>
  );
}
