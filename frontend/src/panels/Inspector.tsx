import { useWorkbench } from "../store/workbenchStore";

const PARTICLE_TABS = ["State", "Characteristics", "History", "Evaluation", "Provenance"] as const;
const COMP_TABS = ["State", "Competition", "Provenance"] as const;
const MATH_TABS = [
  "State",
  "Characteristics",
  "History",
  "Model structure",
  "Source changes",
  "Evaluation",
  "Provenance",
] as const;

export function Inspector() {
  const selection = useWorkbench((s) => s.selection);
  const tab = useWorkbench((s) => s.inspectorTab);
  const setTab = useWorkbench((s) => s.setInspectorTab);
  const mathJob = useWorkbench((s) => s.mathJob);
  const geo = useWorkbench((s) => s.geo);
  const competition = useWorkbench((s) => s.competition);
  const sessionId = useWorkbench((s) => s.sessionId);

  const tabs =
    selection.kind === "math_program"
      ? MATH_TABS
      : selection.kind === "particle"
        ? PARTICLE_TABS
        : selection.kind === "measurement" || selection.kind === "prediction"
          ? COMP_TABS
          : competition
            ? (["State", "Competition", "Provenance"] as const)
            : (["State", "Provenance"] as const);

  let body: unknown = { message: "Select a particle on the map, or inspect a math archive." };
  if (selection.kind === "particle") {
    const d = selection.detail || {};
    if (tab === "State") {
      body = {
        entity_id: d.entity_id || d.particle_id,
        entity_category: d.entity_category,
        lon: d.lon,
        lat: d.lat,
        x_m: d.x_m,
        y_m: d.y_m,
        age_s: d.age_s,
        observation_id: d.observation_id,
        step_index: d.step_index,
        sim_time_s: d.sim_time_s,
        field_u_m_s: d.field_u_m_s ?? d.u_observed_m_s ?? d.field_u,
        field_v_m_s: d.field_v_m_s ?? d.v_observed_m_s ?? d.field_v,
        field_speed_m_s: d.field_speed_m_s ?? d.field_speed,
        u_integration_m_s: d.u_integration_m_s,
        v_integration_m_s: d.v_integration_m_s,
        diffusion_scale_1d_m: d.diffusion_scale_1d_m,
        diffusion_scale_2d_rms_m: d.diffusion_scale_2d_rms_m,
        temporal_semantics: d.temporal_semantics,
        units: d.units,
      };
    } else if (tab === "Characteristics") {
      body = {
        model_id: d.model_id,
        model_assumptions: d.model_assumptions,
        seed: d.seed,
        kind: d.kind,
        note: d.note,
        source_code: null,
      };
    } else if (tab === "History") {
      body = { history_lonlat: d.history_lonlat };
    } else if (tab === "Evaluation") {
      body = {
        observation:
          "Passive tracer — no fitness score. Field sample is synthetic environmental state only.",
        field_speed_m_s: d.field_speed_m_s ?? d.field_speed,
        position_uncertainty_m: d.position_uncertainty_m,
      };
    } else if (tab === "Provenance") {
      body = {
        session_id: sessionId,
        experiment_id: geo?.experiment_id,
        environment_name: geo?.environment_name,
        model_id: d.model_id,
        seed: d.seed,
        coupled_to_openevolve: false,
        source_program: null,
        environmental_data: geo?.environmental_data,
      };
    }
  } else if (selection.kind === "measurement" || selection.kind === "prediction") {
    if (tab === "Competition") {
      body = {
        selection: selection.kind,
        feature: selection.detail,
        team_scores: competition?.teams ?? null,
        note: competition
          ? undefined
          : "No competition result available — values not invented.",
      };
    } else if (tab === "Provenance") {
      body = {
        session_id: sessionId,
        competition: competition?.competition ?? null,
        models: competition?.models ?? null,
        environmental_data: competition?.environmental_data ?? null,
        coupled_to_entity_control: competition?.coupled_to_entity_control ?? null,
      };
    } else {
      body = {
        kind: selection.kind,
        observed_or_predicted: selection.detail,
        units: "m/s",
        t_obs_s: competition?.t_obs_s ?? null,
        t_forecast_s: competition?.t_forecast_s ?? null,
      };
    }
  } else if (tab === "Competition") {
    body = competition
      ? {
          ranking: competition.ranking,
          teams: competition.teams,
          models: competition.models,
          t_obs_s: competition.t_obs_s,
          t_forecast_s: competition.t_forecast_s,
          units: "m/s",
        }
      : { status: "unavailable — run Blue / Red comparison first" };
  } else if (selection.kind === "none" && tab === "Provenance") {
    body = {
      session_id: sessionId,
      tracks: {
        geographic: "synthetic Kuroshima Channel tracers",
        competition: "Blue/Red scientific prediction (independent of entity control)",
        mathematical: "OpenEvolve / SciPy / OpenSpiel (independent)",
      },
      note: "No evolved program is assigned to geographic particles.",
    };
  } else if (mathJob && tab === "Evaluation") {
    body = mathJob;
  }

  return (
    <aside className="panel right">
      <h2>Inspector</h2>
      <div className="tabs">
        {tabs.map((t) => (
          <button
            key={t}
            type="button"
            className={tab === t ? "tab active" : "tab"}
            onClick={() => setTab(t)}
          >
            {t}
          </button>
        ))}
      </div>
      <div className="selection-label mono">
        {selection.kind === "particle"
          ? `particle · ${selection.id}`
          : selection.kind === "math_program"
            ? `program · ${selection.id}`
            : selection.kind === "measurement"
              ? "measurement location"
              : selection.kind === "prediction"
                ? `prediction · ${String(selection.detail?.team ?? "")}`
                : "nothing selected"}
      </div>
      <pre className="inspector-body">{JSON.stringify(body, null, 2)}</pre>
      {selection.kind === "particle" && (
        <p className="hint">
          Source-code / model-structure tabs are withheld for particles — no program association
          exists.
        </p>
      )}
    </aside>
  );
}
