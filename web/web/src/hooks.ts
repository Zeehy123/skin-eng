import { useEffect, useState } from "react";
import { nextQuestion, recommend } from "./api";
import type { NextResponse, QuizRequest, Result } from "./types";

interface Loaded<T> {
  data: T | null;
  error: string | null;
}

/** Runs an async call whenever `request` changes, ignoring answers that arrive too late. */
function useCall<T>(enabled: boolean, request: QuizRequest, call: (r: QuizRequest) => Promise<T>) {
  const [state, setState] = useState<Loaded<T>>({ data: null, error: null });
  const key = JSON.stringify(request);

  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;
    setState({ data: null, error: null });
    call(request)
      .then((data) => !cancelled && setState({ data, error: null }))
      .catch((error: Error) => !cancelled && setState({ data: null, error: error.message }));
    return () => {
      cancelled = true;
    };
    // `key` stands for the whole request.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, key]);

  return state;
}

export const useNextQuestion = (enabled: boolean, request: QuizRequest) =>
  useCall<NextResponse>(enabled, request, nextQuestion);

export const useRecommendation = (enabled: boolean, request: QuizRequest) =>
  useCall<Result>(enabled, request, recommend);
