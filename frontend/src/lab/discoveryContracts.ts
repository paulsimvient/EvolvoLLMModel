/** Shared discovery domain contracts — mirrors backend discovery_contracts.py */

export const EXPERIMENT_SORTING = "sorting_network_compactness_v1";
export const EXPERIMENT_SCALAR = "scalar_expression_control_v1";
export const EXPERIMENT_COMPRESSION = "lossless_reconstruction_efficiency_v1";
export const EXPERIMENT_COMPOSITION = "computational_composition_generalization_v1";

export const CONDITION_SEED_REFERENCE = "seed_reference";
export const CONDITION_KNOWN_REFERENCE = "known_reference_19";
export const CONDITION_KNOWN_RLE_REFERENCE = "known_reference_rle";
export const CONDITION_LLM_SAMPLE = "llm_sample";
export const CONDITION_EVOLUTIONARY = "evolutionary";

export type DiscoveryCondition =
  | typeof CONDITION_SEED_REFERENCE
  | typeof CONDITION_KNOWN_REFERENCE
  | typeof CONDITION_KNOWN_RLE_REFERENCE
  | typeof CONDITION_LLM_SAMPLE
  | typeof CONDITION_EVOLUTIONARY;

export type RunnableCondition = typeof CONDITION_LLM_SAMPLE | typeof CONDITION_EVOLUTIONARY;

export type DiscoverySelection = {
  experiment_id: string | null;
  benchmark_id: "sorting" | "scalar" | "compression" | "composition" | null;
  condition: DiscoveryCondition | null;
  run_id: string | null;
  candidate_id: string | null;
  evaluation_id: string | null;
  observation_index: number | null;
  evidence_seal_id: string | null;
  knowledge_artifact_id: string | null;
};

export const EMPTY_DISCOVERY_SELECTION: DiscoverySelection = {
  experiment_id: EXPERIMENT_SORTING,
  benchmark_id: "sorting",
  condition: CONDITION_EVOLUTIONARY,
  run_id: null,
  candidate_id: null,
  evaluation_id: null,
  observation_index: 0,
  evidence_seal_id: null,
  knowledge_artifact_id: null,
};

export const CONDITION_LABELS: Record<DiscoveryCondition, string> = {
  [CONDITION_SEED_REFERENCE]: "Original seed",
  [CONDITION_KNOWN_REFERENCE]: "Known 19-CE Batcher reference",
  [CONDITION_KNOWN_RLE_REFERENCE]: "Known RLE reference pipeline",
  [CONDITION_LLM_SAMPLE]: "Independent LLM sampling",
  [CONDITION_EVOLUTIONARY]: "Native OpenEvolve",
};

export const KNOWLEDGE_STATUS_LABELS: Record<string, string> = {
  reference_knowledge: "Reference knowledge",
  proposed_artifact: "Proposed artifact",
  evolutionary_discovery: "Evolutionary discovery",
  independently_verified: "Independently verified",
  scientifically_accepted: "Scientifically accepted",
};

export function historyLabel(condition: DiscoveryCondition | null): string {
  if (condition === CONDITION_LLM_SAMPLE) return "Independent proposal evaluations";
  if (condition === CONDITION_EVOLUTIONARY) return "Evolutionary evaluator history";
  return "Recorded evaluations";
}

export function isRunnable(condition: DiscoveryCondition | null): condition is RunnableCondition {
  return condition === CONDITION_LLM_SAMPLE || condition === CONDITION_EVOLUTIONARY;
}

export function experimentForBenchmark(benchmark: DiscoverySelection["benchmark_id"]): string {
  if (benchmark === "composition") return EXPERIMENT_COMPOSITION;
  if (benchmark === "compression") return EXPERIMENT_COMPRESSION;
  if (benchmark === "scalar") return EXPERIMENT_SCALAR;
  return EXPERIMENT_SORTING;
}

const STORAGE_KEY = "evostrategy.discovery.selection.v1";

export function loadPersistedSelection(): DiscoverySelection {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return {...EMPTY_DISCOVERY_SELECTION};
    const parsed = JSON.parse(raw) as Partial<DiscoverySelection>;
    return {...EMPTY_DISCOVERY_SELECTION, ...parsed};
  } catch {
    return {...EMPTY_DISCOVERY_SELECTION};
  }
}

export function persistSelection(selection: DiscoverySelection): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(selection));
  } catch {
    // Ignore quota / private-mode failures; in-memory store remains authoritative for the session.
  }
}
