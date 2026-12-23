import { useEffect, useMemo, useReducer, useState } from "react";
import { getMeta } from "./api";
import ConcernPicker from "./components/ConcernPicker";
import Layout from "./components/Layout";
import ProfileScreen from "./components/ProfileScreen";
import QuestionScreen from "./components/QuestionScreen";
import ResultScreen from "./components/ResultScreen";
import Welcome from "./components/Welcome";
import { useNextQuestion } from "./hooks";
import { initialState, reducer } from "./state";
import type { Meta, QuizRequest } from "./types";

export default function App() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [state, dispatch] = useReducer(reducer, initialState);

  useEffect(() => {
    getMeta()
      .then(setMeta)
      .catch((error: Error) => setMetaError(error.message));
  }, []);

  useEffect(() => {
    if (!meta) return;
    document.title = `${meta.brand.name}: skin quiz`;
  }, [meta]);

  // What the server needs to know to pick the next question or build the result.
  const request: QuizRequest = useMemo(
    () => ({
      answers: state.answers,
      concerns: state.stage === "basics" || state.stage === "profile" ? [] : state.concerns,
      declared_skin_type: state.declaredSkinType,
    }),
    [state.answers, state.concerns, state.stage, state.declaredSkinType],
  );

  const asking = state.stage === "basics" || state.stage === "followups";
  const next = useNextQuestion(asking, request);
  const current = next.data?.status === "question" ? next.data : null;

  // When the server says there is nothing left to ask, move to the next stage.
  useEffect(() => {
    if (next.data?.status !== "done") return;
    dispatch({ type: state.stage === "basics" ? "basicsDone" : "followupsDone" });
  }, [next.data, state.stage]);

  if (metaError) {
    return (
      <Layout brandName="Skin quiz" disclaimer="">
        <p role="alert" className="error">
          {metaError}
        </p>
      </Layout>
    );
  }
  if (!meta) {
    return (
      <Layout brandName="Skin quiz" disclaimer="">
        <p aria-live="polite">Loading…</p>
      </Layout>
    );
  }

  return (
    <Layout brandName={meta.brand.name} disclaimer={meta.disclaimer}>
      {state.stage === "welcome" && (
        <Welcome
          skinTypes={meta.skin_types}
          onStart={(declared) => dispatch({ type: "start", declaredSkinType: declared })}
        />
      )}

      {asking && next.error && (
        <p role="alert" className="error">
          {next.error}
        </p>
      )}
      {asking && !next.error && !current && <p aria-live="polite">Loading…</p>}
      {asking && current && (
        <QuestionScreen
          key={current.question.code}
          question={current.question}
          progress={current.progress}
          onAnswer={(options) =>
            dispatch({ type: "answer", code: current.question.code, options })
          }
          onBack={() => dispatch({ type: "back" })}
        />
      )}

      {state.stage === "profile" && (
        <ProfileScreen
          request={request}
          skinTypes={meta.skin_types}
          onChoose={(value) => dispatch({ type: "setSkinType", value })}
          onContinue={() => dispatch({ type: "continueToConcerns" })}
          onBack={() => dispatch({ type: "back" })}
          onRestart={() => dispatch({ type: "restart" })}
        />
      )}

      {state.stage === "concerns" && (
        <ConcernPicker
          concerns={meta.concerns}
          selected={state.concerns}
          onChoose={(concerns) => dispatch({ type: "chooseConcerns", concerns })}
          onBack={() => dispatch({ type: "back" })}
        />
      )}

      {state.stage === "result" && (
        <ResultScreen
          request={request}
          meta={meta}
          onBack={() => dispatch({ type: "back" })}
          onRestart={() => dispatch({ type: "restart" })}
        />
      )}
    </Layout>
  );
}
