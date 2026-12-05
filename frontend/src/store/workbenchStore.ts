import { create } from "zustand";
import {
  api,
  type CompetitionResult,
  type GeoState,
  type Health,
  type MathHistItem,
} from "../api/client";

export type Selection =
  | { kind: "none" }
  | { kind: "particle"; id: string; detail?: Record<string, unknown> }
  | { kind: "measurement"; detail?: Record<string, unknown> }
  | { kind: "prediction"; detail?: Record<string, unknown> }
  | { kind: "math_program"; id: string; detail?: Record<string, unknown> };

export type LayerVisibility = {
  particles: boolean;
  trails: boolean;
  field: boolean;
  boundary: boolean;
  landmask: boolean;
  observations: boolean;
  predictionsBlue: boolean;
  predictionsRed: boolean;
  residuals: boolean;
};

type WorkbenchState = {
  health: Health | null;
  geo: GeoState | null;
  sessionId: string | null;
  competition: CompetitionResult | null;
  selection: Selection;
  layers: LayerVisibility;
  seed: number;
  population: number;
  maxSteps: number;
  playbackSpeed: number;
  inspectorTab: string;
  mathHistory: MathHistItem[];
  mathJob: Record<string, unknown> | null;
  evolutionInventory: Record<string, unknown> | null;
  lineageInventory: Record<string, unknown> | null;
  bottomHeight: number;
  error: string | null;
  pollMs: number;
  setLayer: (k: keyof LayerVisibility, v: boolean) => void;
  setSeed: (n: number) => void;
  setPopulation: (n: number) => void;
  setMaxSteps: (n: number) => void;
  setPlaybackSpeed: (n: number) => void;
  setInspectorTab: (t: string) => void;
  setBottomHeight: (h: number) => void;
  selectParticle: (id: string | null) => Promise<void>;
  selectCompetitionFeature: (kind: "measurement" | "prediction", detail: Record<string, unknown>) => void;
  refreshHealth: () => Promise<void>;
  refreshGeo: () => Promise<void>;
  ensureSession: () => Promise<string>;
  resetGeo: () => Promise<void>;
  play: () => Promise<void>;
  pause: () => Promise<void>;
  step: () => Promise<void>;
  seek: (frame: number) => Promise<void>;
  runCompetition: () => Promise<void>;
  loadMathHistory: () => Promise<void>;
  startMath: () => Promise<void>;
  runScipy: () => Promise<void>;
  runOpenSpiel: () => Promise<void>;
  loadEvolutionInventory: () => Promise<void>;
  loadLineageInventory: () => Promise<void>;
};

function stripSession(geo: GeoState & { session_id?: string }): GeoState {
  const { session_id: _sid, ...rest } = geo;
  return { ...rest, session_id: geo.session_id };
}

export const useWorkbench = create<WorkbenchState>((set, get) => ({
  health: null,
  geo: null,
  sessionId: null,
  competition: null,
  selection: { kind: "none" },
  layers: {
    particles: true,
    trails: true,
    field: true,
    boundary: true,
    landmask: true,
    observations: true,
    predictionsBlue: true,
    predictionsRed: true,
    residuals: true,
  },
  seed: 42,
  population: 80,
  maxSteps: 600,
  playbackSpeed: 1,
  inspectorTab: "State",
  mathHistory: [],
  mathJob: null,
  evolutionInventory: null,
  lineageInventory: null,
  bottomHeight: 220,
  error: null,
  pollMs: 250,

  setLayer: (k, v) => set((s) => ({ layers: { ...s.layers, [k]: v } })),
  setSeed: (n) => set({ seed: n }),
  setPopulation: (n) => set({ population: n }),
  setMaxSteps: (n) => set({ maxSteps: n }),
  setPlaybackSpeed: (n) => set({ playbackSpeed: n, pollMs: Math.max(80, Math.round(250 / n)) }),
  setInspectorTab: (t) => set({ inspectorTab: t }),
  setBottomHeight: (h) => set({ bottomHeight: h }),

  selectCompetitionFeature: (kind, detail) => {
    set({
      selection: { kind, detail },
      inspectorTab: "State",
    });
  },

  selectParticle: async (id) => {
    if (!id) {
      set({ selection: { kind: "none" }, inspectorTab: "State" });
      return;
    }
    try {
      const sid = get().sessionId;
      const detail = sid ? await api.sessionParticle(sid, id) : await api.geoParticle(id);
      set({ selection: { kind: "particle", id, detail }, inspectorTab: "State" });
    } catch (e) {
      set({ error: String(e), selection: { kind: "particle", id } });
    }
  },

  refreshHealth: async () => {
    try {
      set({ health: await api.health(), error: null });
    } catch (e) {
      set({ error: String(e) });
    }
  },

  ensureSession: async () => {
    const existing = get().sessionId;
    if (existing) return existing;
    const { seed, population, maxSteps } = get();
    const created = await api.createSession({
      seed,
      population,
      max_steps: maxSteps,
    });
    set({
      sessionId: created.session_id,
      geo: { ...created.state, session_id: created.session_id },
    });
    return created.session_id;
  },

  refreshGeo: async () => {
    try {
      const sid = get().sessionId;
      if (sid) {
        const geo = await api.sessionState(sid);
        set({ geo: stripSession(geo), error: null });
      } else {
        const geo = await api.geoState();
        set({ geo, error: null });
      }
    } catch (e) {
      set({ error: String(e) });
    }
  },

  resetGeo: async () => {
    const { seed, population, maxSteps, sessionId } = get();
    if (sessionId) {
      const geo = await api.sessionReset(sessionId, {
        seed,
        population,
        max_steps: maxSteps,
      });
      set({ geo: stripSession(geo), selection: { kind: "none" }, competition: null });
      return;
    }
    const geo = await api.geoReset({ seed, population, max_steps: maxSteps });
    set({ geo, selection: { kind: "none" }, competition: null });
  },

  play: async () => {
    const sid = get().sessionId;
    if (sid) {
      set({ geo: stripSession(await api.sessionPlay(sid)) });
      return;
    }
    set({ geo: await api.geoPlay() });
  },

  pause: async () => {
    const sid = get().sessionId;
    if (sid) {
      set({ geo: stripSession(await api.sessionPause(sid)) });
      return;
    }
    set({ geo: await api.geoPause() });
  },

  step: async () => {
    const sid = get().sessionId;
    if (sid) {
      set({ geo: stripSession(await api.sessionStep(sid, 1)) });
      return;
    }
    set({ geo: await api.geoStep(1) });
  },

  seek: async (frame) => {
    const sid = get().sessionId;
    if (sid) {
      set({ geo: stripSession(await api.sessionSeek(sid, frame)), selection: get().selection });
      return;
    }
    set({ geo: await api.geoSeek(frame), selection: get().selection });
  },

  runCompetition: async () => {
    try {
      const sid = await get().ensureSession();
      const competition = await api.sessionCompetition(sid, {
        n_obs: 24,
        forecast_horizon_s: 1800,
        obs_seed: 0,
      });
      set({ competition, error: null, inspectorTab: "Competition" });
    } catch (e) {
      set({ error: String(e) });
    }
  },

  loadMathHistory: async () => {
    const r = await api.mathHistorical();
    set({ mathHistory: r.items });
  },

  startMath: async () => {
    const started = await api.mathDiscover(2, "qwen2.5-coder:7b");
    set({ mathJob: started });
    const poll = async () => {
      const j = await api.mathJob(started.job_id);
      set({ mathJob: j });
      if (j.status === "running" || j.status === "queued") {
        setTimeout(poll, 2500);
      }
    };
    setTimeout(poll, 1500);
  },

  runScipy: async () => set({ mathJob: await api.scipyBaseline() }),
  runOpenSpiel: async () => set({ mathJob: await api.openspiel(50) }),

  loadEvolutionInventory: async () => {
    try {
      set({ evolutionInventory: await api.evolutionInventory(), error: null });
    } catch (e) {
      set({ error: String(e) });
    }
  },

  loadLineageInventory: async () => {
    try {
      set({ lineageInventory: await api.lineageInventory(), error: null });
    } catch (e) {
      set({ error: String(e) });
    }
  },
}));
