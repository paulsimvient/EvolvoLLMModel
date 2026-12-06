export type PerspectiveId = "world" | "engineering" | "evidence";

export type ProtocolId =
  | "representation"
  | "collective"
  | "geographic"
  | "evolution"
  | "lineage"
  | "sensing";

export type RepFit = {
  representation_id: string;
  formula: string;
  parameter_count: number;
  a: number;
  b: number;
  train_rmse: number;
  held_out_rmse: number;
  predictions?: number[];
  held_out_predictions?: number[];
};

export type RepExperiment = {
  experiment_id: string;
  protocol_id: string;
  truth?: string;
  training_observations: { x: number; y: number }[];
  held_out_observations: { x: number; y: number }[];
  fits: RepFit[];
  comparison: Record<string, unknown>;
  claims?: { established?: string; not_established?: string[] };
  verification?: { status?: string; max_abs_error?: number; note?: string; issues?: string[] };
  load_time_numerical_check?: { status?: string; note?: string };
  content_sha256?: string;
  provenance?: Record<string, unknown>;
};

export type EvidenceGraph = {
  experiment_id: string;
  nodes: { id: string; kind: string; label: string }[];
  edges: { from: string; to: string; rel: string }[];
  unavailable: { rel: string; note: string }[];
  refit_performed: boolean;
};
