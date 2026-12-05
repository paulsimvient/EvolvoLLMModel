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
  live_step_index?: number;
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
  session_id?: string;
  evidence?: string;
};

export type CompetitionResult = {
  competition: string;
  coupled_to_entity_control: boolean;
  t_obs_s: number;
  t_forecast_s: number;
  forecast_horizon_s: number;
  n_obs: number;
  environmental_data: string;
  competition_id?: string;
  experiment_id?: string;
  observation_frame_index?: number;
  ranking_note?: string;
  comparison_status?: "complete" | "incomplete";
  comparison_note?: string;
  teams: Array<{
    team: string;
    model_id: string;
    complete: boolean;
    scientifically_interpretable?: boolean;
    n: number;
    mae: number | null;
    rmse: number | null;
    bias_u: number | null;
    bias_v: number | null;
    wall_time_s: number;
    units?: { error: string; time: string };
    note?: string;
    fit?: Record<string, unknown>;
  }>;
  ranking: Array<{
    team: string;
    rmse: number | null;
    mae: number | null;
    scientifically_interpretable?: boolean;
  }>;
  error_timeline: Array<{
    t_forecast_s: number;
    lead_s: number;
    blue_rmse: number | null;
    red_rmse: number | null;
    blue_mae: number | null;
    red_mae: number | null;
  }>;
  observations: GeoJSONFC;
  predictions_blue: GeoJSONFC;
  predictions_red: GeoJSONFC;
  residuals: GeoJSONFC;
  models?: Record<string, { model_id: string; description: string }>;
  session_id?: string;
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
  geoCompetition: (body?: {
    n_obs?: number;
    forecast_horizon_s?: number;
    obs_seed?: number;
  }) =>
    req<CompetitionResult>("/api/geo/competition", {
      method: "POST",
      body: JSON.stringify(body ?? { n_obs: 24, forecast_horizon_s: 1800, obs_seed: 0 }),
    }),
  createSession: (body: { seed: number; population: number; max_steps: number }) =>
    req<{ session_id: string; state: GeoState }>("/api/geo/sessions", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  sessionState: (id: string) =>
    req<GeoState & { session_id: string }>(`/api/geo/sessions/${id}/state`),
  sessionTick: (id: string) =>
    req<GeoState & { session_id: string }>(`/api/geo/sessions/${id}/tick`, {
      method: "POST",
      body: "{}",
    }),
  sessionReset: (id: string, body: { seed: number; population: number; max_steps: number }) =>
    req<GeoState & { session_id: string }>(`/api/geo/sessions/${id}/reset`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  sessionPlay: (id: string) =>
    req<GeoState & { session_id: string }>(`/api/geo/sessions/${id}/play`, {
      method: "POST",
      body: "{}",
    }),
  sessionPause: (id: string) =>
    req<GeoState & { session_id: string }>(`/api/geo/sessions/${id}/pause`, {
      method: "POST",
      body: "{}",
    }),
  sessionStep: (id: string, n = 1) =>
    req<GeoState & { session_id: string }>(`/api/geo/sessions/${id}/step?n=${n}`, {
      method: "POST",
      body: "{}",
    }),
  sessionSeek: (id: string, frame_index: number) =>
    req<GeoState & { session_id: string }>(`/api/geo/sessions/${id}/seek`, {
      method: "POST",
      body: JSON.stringify({ frame_index }),
    }),
  geoTick: () => req<GeoState>("/api/geo/tick", { method: "POST", body: "{}" }),
  sessionParticle: (sid: string, pid: string) =>
    req<Record<string, unknown>>(`/api/geo/sessions/${sid}/particle/${pid}`),
  sessionCompetition: (
    id: string,
    body?: { n_obs?: number; forecast_horizon_s?: number; obs_seed?: number },
  ) =>
    req<CompetitionResult>(`/api/geo/sessions/${id}/competition`, {
      method: "POST",
      body: JSON.stringify(body ?? { n_obs: 24, forecast_horizon_s: 1800, obs_seed: 0 }),
    }),
  mathHistorical: () => req<{ items: MathHistItem[] }>("/api/math/historical"),
  mathDiscover: (iterations: number, model: string) =>
    req<{ job_id: string; status: string }>("/api/math/discover", {
      method: "POST",
      body: JSON.stringify({ iterations, model }),
    }),
  mathJob: (id: string) => req<Record<string, unknown>>(`/api/math/jobs/${id}`),
  scipyBaseline: () =>
    req<Record<string, unknown>>("/api/math/scipy-baseline", { method: "POST", body: "{}" }),
  openspiel: (iterations = 50) =>
    req<Record<string, unknown>>("/api/verify/openspiel", {
      method: "POST",
      body: JSON.stringify({ iterations }),
    }),
  evolutionInventory: () => req<Record<string, unknown>>("/api/math/evolution-inventory"),
  lineageInventory: () => req<Record<string, unknown>>("/api/math/lineage-inventory"),
};
