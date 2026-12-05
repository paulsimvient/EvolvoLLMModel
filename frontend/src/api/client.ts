const BASE = "";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  const text = await r.text();
  let body: unknown = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    body = { raw: text };
  }
  if (!r.ok) {
    const detail =
      typeof body === "object" && body && "detail" in body
        ? String((body as { detail: unknown }).detail)
        : r.statusText;
    throw new Error(detail);
  }
  return body as T;
}

export type GeoJSONFC = {
  type: "FeatureCollection";
  features: Array<{
    type: "Feature";
    id?: string | number;
    geometry: { type: string; coordinates: unknown };
    properties: Record<string, unknown> | null;
  }>;
};

export type GeoState = {
  workspace: string;
  studio_version: string;
  experiment_id: string;
  model_id: string;
  seed: number;
  population: number;
  max_steps: number;
  step_index: number;
  sim_time_s: number;
  playing: boolean;
  mode: "live" | "playback";
  frame_count: number;
  environmental_data: string;
  coupled_to_openevolve: boolean;
  study_center?: { lon: number; lat: number };
  dt_seconds: number;
  particles: GeoJSONFC;
  trails: GeoJSONFC;
  field: GeoJSONFC;
  boundary: GeoJSONFC;
  landmask?: GeoJSONFC;
  environment_name?: string;
  clock: string;
};

export type Health = {
  studio_version: string;
  packages: Record<string, { ok?: boolean; version?: string }>;
  ollama: { ok?: boolean; models?: string[] };
  tracks?: Record<string, unknown>;
  execution_policy?: Record<string, string>;
};

export type MathHistItem = {
  id: string;
  path: string;
  metrics: Record<string, number>;
  best_program: string;
};

export const api = {
  health: () => req<Health>("/api/health"),
  geoState: () => req<GeoState>("/api/geo/state"),
  geoReset: (body: { seed: number; population: number; max_steps: number }) =>
    req<GeoState>("/api/geo/reset", { method: "POST", body: JSON.stringify(body) }),
  geoPlay: () => req<GeoState>("/api/geo/play", { method: "POST", body: "{}" }),
  geoPause: () => req<GeoState>("/api/geo/pause", { method: "POST", body: "{}" }),
  geoStep: (n = 1) => req<GeoState>(`/api/geo/step?n=${n}`, { method: "POST", body: "{}" }),
  geoSeek: (frame_index: number) =>
    req<GeoState>("/api/geo/seek", {
      method: "POST",
      body: JSON.stringify({ frame_index }),
    }),
  geoParticle: (id: string) => req<Record<string, unknown>>(`/api/geo/particle/${id}`),
  mathHistorical: () => req<{ items: MathHistItem[] }>("/api/math/historical"),
  mathDiscover: (iterations: number, model: string) =>
    req<{ job_id: string; status: string }>("/api/math/discover", {
      method: "POST",
      body: JSON.stringify({ iterations, model }),
    }),
  mathJob: (id: string) => req<Record<string, unknown>>(`/api/math/jobs/${id}`),
  scipyBaseline: () => req<Record<string, unknown>>("/api/math/scipy-baseline", { method: "POST", body: "{}" }),
  openspiel: (iterations = 50) =>
    req<Record<string, unknown>>("/api/verify/openspiel", {
      method: "POST",
      body: JSON.stringify({ iterations }),
    }),
};
