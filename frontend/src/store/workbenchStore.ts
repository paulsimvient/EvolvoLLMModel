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
  loading: boolean;
  pollMs: number;
  _geoEpoch: number;
  setLayer: (k: keyof LayerVisibility, v: boolean) => void;
  setSeed: (n: number) => void;
  setPopulation: (n: number) => void;
  setMaxSteps: (n: number) => void;
  setPlaybackSpeed: (n: number) => void;
  setInspectorTab: (t: string) => void;
  setBottomHeight: (h: number) => void;
  selectParticle: (id: string | null) => Promise<void>;
  selectCompetitionFeature: (
    kind: "measurement" | "prediction",
    detail: Record<string, unknown>,
  ) => void;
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

async function refreshSelectedParticle(get: () => WorkbenchState, set: (p: Partial<WorkbenchState>) => void) {
  const sel = get().selection;
  if (sel.kind !== "particle") return;
  const sid = get().sessionId;
  try {
    const detail = sid
      ? await api.sessionParticle(sid, sel.id)
      : await api.geoParticle(sel.id);
    set({ selection: { kind: "particle", id: sel.id, detail } });
  } catch {
    // Keep prior detail; surface via next error path if needed.
  }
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
  loading: false,
  pollMs: 250,
  _geoEpoch: 0,

  setLayer: (k, v) => set((s) => ({ layers: { ...s.layers, [k]: v } })),
  setSeed: (n) => set({ seed: n }),
  setPopulation: (n) => set({ population: n }),
  setMaxSteps: (n) => set({ maxSteps: n }),
  setPlaybackSpeed: (n) =>
    set({ playbackSpeed: n, pollMs: Math.max(80, Math.round(250 / n)) }),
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
      set({ selection: { kind: "particle", id, detail }, inspectorTab: "State", error: null });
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
      _geoEpoch: get()._geoEpoch + 1,
    });
    return created.session_id;
  },

  refreshGeo: async () => {
    const epoch = get()._geoEpoch + 1;
    set({ _geoEpoch: epoch, loading: true });
    try {
      const sid = get().sessionId;
      let geo: GeoState;
      if (sid) {
        // Sync flags with a read-only GET first so a server-side pause cannot be
        // overridden by a stale client playing=true (R10/R13).
        geo = stripSession(await api.sessionState(sid));
        if (geo.playing && geo.mode === "live") {
          geo = stripSession(await api.sessionTick(sid));
        }
      } else {
        geo = await api.geoState();
      }
      if (get()._geoEpoch !== epoch) return; // stale response
      set({ geo, error: null, loading: false });
      await refreshSelectedParticle(get, set);
    } catch (e) {
      if (get()._geoEpoch !== epoch) return;
      set({ error: String(e), loading: false });
    }
  },

  resetGeo: async () => {
    const { seed, population, maxSteps, sessionId } = get();
    set({ loading: true });
    try {
      if (sessionId) {
        const geo = await api.sessionReset(sessionId, {
          seed,
          population,
          max_steps: maxSteps,
        });
        set({
          geo: stripSession(geo),
          selection: { kind: "none" },
          competition: null,
          loading: false,
          _geoEpoch: get()._geoEpoch + 1,
        });
        return;
      }
      const geo = await api.geoReset({ seed, population, max_steps: maxSteps });
      set({
        geo,
        selection: { kind: "none" },
        competition: null,
        loading: false,
        _geoEpoch: get()._geoEpoch + 1,
      });
    } catch (e) {
      set({ error: String(e), loading: false });
    }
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
    const epoch = get()._geoEpoch + 1;
    set({ _geoEpoch: epoch, loading: true });
    try {
      const geo = sid
        ? stripSession(await api.sessionStep(sid, 1))
        : await api.geoStep(1);
      if (get()._geoEpoch !== epoch) return;
      set({ geo, loading: false, error: null });
      await refreshSelectedParticle(get, set);
    } catch (e) {
      if (get()._geoEpoch !== epoch) return;
      set({ error: String(e), loading: false });
    }
  },

  seek: async (frame) => {
    const sid = get().sessionId;
    const epoch = get()._geoEpoch + 1;
    set({ _geoEpoch: epoch });
    try {
      const geo = sid
        ? stripSession(await api.sessionSeek(sid, frame))
        : await api.geoSeek(frame);
      if (get()._geoEpoch !== epoch) return;
      set({ geo, selection: get().selection });
      await refreshSelectedParticle(get, set);
    } catch (e) {
      if (get()._geoEpoch !== epoch) return;
      set({ error: String(e) });
    }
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
    try {
      const started = await api.mathDiscover(2, "qwen2.5-coder:7b");
      set({ mathJob: started, error: null });
    } catch (e) {
      set({
        mathJob: {
          status: "denied",
          hold: true,
          message: String(e),
        },
        error: String(e),
      });
    }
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
