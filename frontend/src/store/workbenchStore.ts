import { create } from "zustand";
import { api, type GeoState, type Health, type MathHistItem } from "../api/client";

export type Selection =
  | { kind: "none" }
  | { kind: "particle"; id: string; detail?: Record<string, unknown> }
  | { kind: "math_program"; id: string; detail?: Record<string, unknown> };

export type LayerVisibility = {
  particles: boolean;
  trails: boolean;
  field: boolean;
  boundary: boolean;
  landmask: boolean;
};

type WorkbenchState = {
  health: Health | null;
  geo: GeoState | null;
  selection: Selection;
  layers: LayerVisibility;
  seed: number;
  population: number;
  maxSteps: number;
  playbackSpeed: number;
  inspectorTab: string;
  mathHistory: MathHistItem[];
  mathJob: Record<string, unknown> | null;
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
  refreshHealth: () => Promise<void>;
  refreshGeo: () => Promise<void>;
  resetGeo: () => Promise<void>;
  play: () => Promise<void>;
  pause: () => Promise<void>;
  step: () => Promise<void>;
  seek: (frame: number) => Promise<void>;
  loadMathHistory: () => Promise<void>;
  startMath: () => Promise<void>;
  runScipy: () => Promise<void>;
  runOpenSpiel: () => Promise<void>;
};

export const useWorkbench = create<WorkbenchState>((set, get) => ({
  health: null,
  geo: null,
  selection: { kind: "none" },
  layers: { particles: true, trails: true, field: true, boundary: true, landmask: true },
  seed: 42,
  population: 80,
  maxSteps: 600,
  playbackSpeed: 1,
  inspectorTab: "State",
  mathHistory: [],
  mathJob: null,
  bottomHeight: 180,
  error: null,
  pollMs: 250,

  setLayer: (k, v) => set((s) => ({ layers: { ...s.layers, [k]: v } })),
  setSeed: (n) => set({ seed: n }),
  setPopulation: (n) => set({ population: n }),
  setMaxSteps: (n) => set({ maxSteps: n }),
  setPlaybackSpeed: (n) => set({ playbackSpeed: n, pollMs: Math.max(80, Math.round(250 / n)) }),
  setInspectorTab: (t) => set({ inspectorTab: t }),
  setBottomHeight: (h) => set({ bottomHeight: h }),

  selectParticle: async (id) => {
    if (!id) {
      set({ selection: { kind: "none" }, inspectorTab: "State" });
      return;
    }
    try {
      const detail = await api.geoParticle(id);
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

  refreshGeo: async () => {
    try {
      const geo = await api.geoState();
      set({ geo, error: null });
      const sel = get().selection;
      if (sel.kind === "particle") {
        // Keep selection; detail refreshed lazily on tab focus.
      }
    } catch (e) {
      set({ error: String(e) });
    }
  },

  resetGeo: async () => {
    const { seed, population, maxSteps } = get();
    const geo = await api.geoReset({ seed, population, max_steps: maxSteps });
    set({ geo, selection: { kind: "none" } });
  },

  play: async () => set({ geo: await api.geoPlay() }),
  pause: async () => set({ geo: await api.geoPause() }),
  step: async () => set({ geo: await api.geoStep(1) }),
  seek: async (frame) => set({ geo: await api.geoSeek(frame), selection: get().selection }),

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
}));
