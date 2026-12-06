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
  showDiagnostics: boolean;
  trailsMode: "selected" | "all";
  _geoEpoch: number;
  _selectionEpoch: number;
  setLayer: (k: keyof LayerVisibility, v: boolean) => void;
  setShowDiagnostics: (v: boolean) => void;
  setTrailsMode: (v: "selected" | "all") => void;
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

async function refreshSelectedParticle(
  get: () => WorkbenchState,
  set: (p: Partial<WorkbenchState>) => void,
) {
  const sel = get().selection;
  if (sel.kind !== "particle") return;
  const requestEpoch = get()._selectionEpoch;
  const particleId = sel.id;
  const experimentId = get().geo?.experiment_id ?? null;
  const viewStep = get().geo?.step_index ?? null;
  const viewMode = get().geo?.mode ?? null;
  const sid = get().sessionId;
  try {
    const detail = sid
      ? await api.sessionParticle(sid, particleId)
      : await api.geoParticle(particleId);
    const cur = get().selection;
    const geo = get().geo;
    // Drop stale responses: selection, experiment, or request generation changed.
    if (get()._selectionEpoch !== requestEpoch) return;
    if (cur.kind !== "particle" || cur.id !== particleId) return;
    if ((geo?.experiment_id ?? null) !== experimentId) return;
    // In playback, require the same absolute step; in live, allow newer live tip.
    if (
      viewMode === "playback" &&
      viewStep != null &&
      geo?.step_index != null &&
      geo.step_index !== viewStep
    ) {
      return;
    }
    if (detail && typeof detail === "object") {
      const d = detail as Record<string, unknown>;
      if (experimentId && d.experiment_id && d.experiment_id !== experimentId) return;
      if (
        viewMode === "playback" &&
        viewStep != null &&
        typeof d.step_index === "number" &&
        d.step_index !== viewStep
      ) {
        return;
      }
    }
    set({ selection: { kind: "particle", id: particleId, detail } });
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
    // Selective trajectory: on by default but MapWorkbench filters to selected tracer.
    trails: true,
    field: true,
    boundary: true,
    landmask: true,
    // Competition layers off until a comparison is run / explicitly enabled.
    observations: false,
    predictionsBlue: false,
    predictionsRed: false,
    residuals: false,
  },
  seed: 42,
  population: 48,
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
  showDiagnostics: false,
  trailsMode: "selected",
  _geoEpoch: 0,
  _selectionEpoch: 0,

  setLayer: (k, v) => set((s) => ({ layers: { ...s.layers, [k]: v } })),
  setShowDiagnostics: (v) => set({ showDiagnostics: v }),
  setTrailsMode: (v) => set({ trailsMode: v }),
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
      set({
        selection: { kind: "none" },
        inspectorTab: "State",
        _selectionEpoch: get()._selectionEpoch + 1,
      });
      return;
    }
    const requestEpoch = get()._selectionEpoch + 1;
    set({
      selection: { kind: "particle", id },
      inspectorTab: "State",
      _selectionEpoch: requestEpoch,
    });
    try {
      const sid = get().sessionId;
      const experimentId = get().geo?.experiment_id ?? null;
      const viewStep = get().geo?.step_index ?? null;
      const detail = sid ? await api.sessionParticle(sid, id) : await api.geoParticle(id);
      if (get()._selectionEpoch !== requestEpoch) return;
      const cur = get().selection;
      if (cur.kind !== "particle" || cur.id !== id) return;
      if ((get().geo?.experiment_id ?? null) !== experimentId) return;
      if (
        get().geo?.mode === "playback" &&
        viewStep != null &&
        get().geo?.step_index !== viewStep
      ) {
        return;
      }
      set({ selection: { kind: "particle", id, detail }, error: null });
    } catch (e) {
      if (get()._selectionEpoch !== requestEpoch) return;
      set({ error: String(e) });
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
