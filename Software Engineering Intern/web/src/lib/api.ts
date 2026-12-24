import type {
  DefaultsResponse,
  ExploreRequest,
  ExploreResponse,
  PreviewRequest,
  PreviewResponse,
} from "./types";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");

async function parseJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return (await res.json()) as T;
}

export async function fetchDefaults(
  signal?: AbortSignal,
  horizonYears?: number,
): Promise<DefaultsResponse> {
  const query = horizonYears !== undefined ? `?horizon_years=${horizonYears}` : "";
  const res = await fetch(`${API_BASE}/api/defaults${query}`, { signal });
  return parseJson<DefaultsResponse>(res);
}

export async function runExplore(
  payload: ExploreRequest,
  signal?: AbortSignal,
): Promise<ExploreResponse> {
  const res = await fetch(`${API_BASE}/api/explore`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  return parseJson<ExploreResponse>(res);
}

export async function runPreview(
  payload: PreviewRequest,
  signal?: AbortSignal,
): Promise<PreviewResponse> {
  const res = await fetch(`${API_BASE}/api/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  return parseJson<PreviewResponse>(res);
}
