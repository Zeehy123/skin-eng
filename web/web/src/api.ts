import type { Meta, NextResponse, QuizRequest, Result } from "./types";

const BASE: string = import.meta.env.VITE_API_URL ?? "";

export class ApiError extends Error {}

function messageFrom(body: unknown, status: number): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map(String).join(" ");
  }
  if (status === 429) return "Too many requests. Please wait a moment and try again.";
  if (status === 503) return "The service is not ready yet. Please try again later.";
  return `Something went wrong (error ${status}).`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(BASE + path, init);
  } catch {
    throw new ApiError("Could not reach the server. Check your connection and try again.");
  }
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(messageFrom(body, response.status));
  return body as T;
}

function post<T>(path: string, body: QuizRequest): Promise<T> {
  return request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export const getMeta = () => request<Meta>("/api/meta/");
export const nextQuestion = (body: QuizRequest) => post<NextResponse>("/api/quiz/next/", body);
export const recommend = (body: QuizRequest) => post<Result>("/api/recommend/", body);
