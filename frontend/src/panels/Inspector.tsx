import { SciRow, SciSection } from "../components/SciSection";
import { useWorkbench } from "../store/workbenchStore";

const PARTICLE_TABS = ["State", "Environment", "History", "Interpretation", "Provenance"] as const;
const COMP_TABS = ["State", "Comparison", "Provenance"] as const;

function fmt(n: unknown, digits = 4): string {
  if (typeof n !== "number" || !Number.isFinite(n)) return "—";
  return n.toFixed(digits);
}

function speed(u: unknown, v: unknown): string {
  if (typeof u !== "number" || typeof v !== "number") return "—";
  return Math.hypot(u, v).toFixed(4);
}

export function Inspector() {
  const selection = useWorkbench((s) => s.selection);
  const tab = useWorkbench((s) => s.inspectorTab);
  const setTab = useWorkbench((s) => s.setInspectorTab);
  const geo = useWorkbench((s) => s.geo);
  const competition = useWorkbench((s) => s.competition);
  const sessionId = useWorkbench((s) => s.sessionId);
  const showDiagnostics = useWorkbench((s) => s.showDiagnostics);

  const tabs =
    selection.kind === "particle"
      ? PARTICLE_TABS
      : selection.kind === "measurement" || selection.kind === "prediction" || competition
        ? COMP_TABS
        : (["State", "Provenance"] as const);

  const d = (selection.kind === "particle" ? selection.detail : undefined) || {};
  const u = d.field_u_m_s ?? d.u_observed_m_s ?? d.field_u;
  const v = d.field_v_m_s ?? d.v_observed_m_s ?? d.field_v;

  return (
    <aside className="panel right" data-testid="world-inspector">
      <h2>Scientific inspector</h2>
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
      <div className="selection-label">
        {selection.kind === "particle"
          ? `Selected tracer · ${selection.id}`
          : selection.kind === "measurement"
            ? "Measurement location"
            : selection.kind === "prediction"
              ? `Prediction · ${String(selection.detail?.team ?? "")}`
              : "No selection — click a tracer on the map"}
      </div>

      {selection.kind === "particle" && tab === "State" && (
        <>
          <SciSection title="Identity">
            <SciRow label="Entity ID" value={String(d.entity_id || d.particle_id || selection.id)} mono />
            <SciRow label="Category" value={String(d.entity_category ?? "passive_tracer")} />
            <SciRow label="Experiment" value={String(geo?.experiment_id ?? "—")} mono />
          </SciSection>
          <SciSection title="State">
            <SciRow label="Longitude / latitude" value={`${fmt(d.lon, 5)}°, ${fmt(d.lat, 5)}°`} mono />
            <SciRow label="Projected (x, y)" value={`${fmt(d.x_m, 2)} m, ${fmt(d.y_m, 2)} m`} mono />
            <SciRow label="Observation time" value={`${fmt(d.sim_time_s, 1)} s (step ${String(d.step_index ?? "—")})`} mono />
            <SciRow label="Simulation age" value={`${fmt(d.age_s, 1)} s`} mono />
          </SciSection>
        </>
      )}

      {selection.kind === "particle" && tab === "Environment" && (
        <SciSection title="Environmental measurements">
          <SciRow label="Current u" value={`${fmt(u)} m/s`} mono hint="Eastward component at observation" />
          <SciRow label="Current v" value={`${fmt(v)} m/s`} mono hint="Northward component at observation" />
          <SciRow label="Current speed" value={`${speed(u, v)} m/s`} mono />
          <SciRow
            label="Diffusion scale (1D)"
            value={`${fmt(d.diffusion_scale_1d_m, 2)} m`}
            mono
            hint="Documented model scale — not trajectory-estimated uncertainty"
          />
          <SciRow label="Diffusion scale (2D RMS)" value={`${fmt(d.diffusion_scale_2d_rms_m, 2)} m`} mono />
          <SciRow
            label="Integration velocity"
            value={`u=${fmt(d.u_integration_m_s)} · v=${fmt(d.v_integration_m_s)} m/s`}
            mono
          />
        </SciSection>
      )}

      {selection.kind === "particle" && tab === "History" && (
        <SciSection title="Recorded trajectory">
          <SciRow
            label="History points"
            value={
              Array.isArray(d.history_lonlat)
                ? `${(d.history_lonlat as unknown[]).length} recorded positions`
                : "unavailable"
            }
          />
          <SciRow
            label="Display policy"
            value="Map shows this tracer’s trail only (not all overlapping trajectories)"
          />
          <SciRow label="Observation ID" value={String(d.observation_id ?? "—")} mono />
        </SciSection>
      )}

      {selection.kind === "particle" && tab === "Interpretation" && (
        <SciSection title="Scientific interpretation">
          <SciRow label="Governing model" value={String(d.model_id ?? geo?.model_id ?? "—")} mono />
          <SciRow
            label="Assumptions"
            value={String(d.model_assumptions ?? "—")}
          />
          <SciRow
            label="Entity capabilities"
            value="None invented — passive environmental tracer only"
          />
          <SciRow
            label="Limitations"
            value="Synthetic currents; presentation landmask does not participate in the numerical advection domain"
          />
        </SciSection>
      )}

      {selection.kind === "particle" && tab === "Provenance" && (
        <SciSection title="Provenance">
          <SciRow label="Session" value={sessionId ?? "—"} mono />
          <SciRow label="Experiment" value={String(geo?.experiment_id ?? "—")} mono />
          <SciRow label="Environment" value={String(geo?.environment_name ?? "—")} />
          <SciRow label="Model version" value={String(d.model_id ?? geo?.model_id ?? "—")} mono />
          <SciRow label="Seed" value={String(d.seed ?? "—")} mono />
          <SciRow label="Units" value={String(d.units ?? "SI (m, s, m/s)")} />
          <SciRow label="Coupled to OpenEvolve" value="No" />
        </SciSection>
      )}

      {(selection.kind === "measurement" || selection.kind === "prediction" || (!selection.kind || selection.kind === "none")) &&
        tab === "Comparison" && (
          <CompetitionInspector />
        )}

      {(selection.kind === "measurement" || selection.kind === "prediction") && tab === "State" && (
        <SciSection title="Selected feature">
          <SciRow label="Kind" value={selection.kind} />
          <SciRow label="Team" value={String(selection.detail?.team ?? "—")} />
          <SciRow
            label="Values"
            value={
              selection.detail
                ? `u=${fmt(selection.detail.u_m_s ?? selection.detail.u)} · v=${fmt(selection.detail.v_m_s ?? selection.detail.v)}`
                : "—"
            }
            mono
          />
          <SciRow label="Note" value="Mathematical prediction models — not geographic agents" />
        </SciSection>
      )}

      {(selection.kind === "none" || tab === "Provenance") && selection.kind !== "particle" && tab === "Provenance" && (
        <SciSection title="Track provenance">
          <SciRow label="World track" value="Synthetic Kuroshima Channel tracers" />
          <SciRow label="Competition" value="Blue/Red environmental prediction (independent)" />
          <SciRow label="Mathematical tracks" value="Evolution / lineage / analysis — independent clocks" />
        </SciSection>
      )}

      {selection.kind === "none" && tab === "State" && (
        <p className="hint">
          Select a passive tracer on the map to inspect identity, environmental measurements, and
          recorded history from the authoritative observation store.
        </p>
      )}

      {showDiagnostics && (
        <details className="diagnostics">
          <summary>Advanced diagnostics (JSON)</summary>
          <pre className="mini">
            {JSON.stringify(
              {
                selection,
                competition_summary: competition
                  ? {
                      comparison_status: competition.comparison_status,
                      ranking: competition.ranking,
                    }
                  : null,
                geo_mode: geo?.mode,
              },
              null,
              2,
            )}
          </pre>
        </details>
      )}
    </aside>
  );
}

function CompetitionInspector() {
  const competition = useWorkbench((s) => s.competition);
  if (!competition) {
    return (
      <p className="hint">
        No Blue/Red comparison loaded. Run a comparison from the experiment panel — values are not
        invented.
      </p>
    );
  }
  const incomplete =
    competition.comparison_status === "incomplete" ||
    competition.ranking?.some((r) => r.scientifically_interpretable === false);

  return (
    <>
      <SciSection title="Comparison status">
        <SciRow label="Status" value={String(competition.comparison_status ?? "recorded")} />
        <SciRow label="Note" value={String(competition.comparison_note ?? competition.ranking_note ?? "—")} />
        <SciRow
          label="Interpretability"
          value={
            incomplete
              ? "Incomplete / rank-deficient — not an ordinary winner/loser ranking"
              : "Scientifically interpretable comparison available"
          }
        />
        <SciRow
          label="Horizon"
          value={`t_obs=${fmt(competition.t_obs_s, 1)} s → t_forecast=${fmt(competition.t_forecast_s, 1)} s`}
          mono
        />
      </SciSection>
      {(competition.teams || []).map((t) => (
        <SciSection key={t.team} title={`${t.team === "blue" ? "Blue" : "Red"} model`}>
          <SciRow label="Model" value={String(t.model_id)} mono />
          <SciRow label="MAE" value={`${fmt(t.mae)} m/s`} mono />
          <SciRow label="RMSE" value={`${fmt(t.rmse)} m/s`} mono />
          <SciRow label="Bias (u, v)" value={`${fmt(t.bias_u)} · ${fmt(t.bias_v)} m/s`} mono />
          <SciRow label="Wall time" value={`${fmt(t.wall_time_s, 4)} s`} mono />
          <SciRow label="Complete" value={t.complete ? "Yes" : "No"} />
          <SciRow
            label="Scientifically interpretable"
            value={t.scientifically_interpretable ? "Yes" : "No — do not treat as competitive rank"}
          />
          <SciRow
            label="Fit status"
            value={
              t.scientifically_interpretable
                ? "Interpretable mathematical fit"
                : String(
                    (t.fit as { status?: string } | undefined)?.status ??
                      "Rank-deficient or incomplete — not a competitive outcome",
                  )
            }
          />
        </SciSection>
      ))}
      <p className="hint">Prediction error is separate from evaluation validity. Models are not agents.</p>
    </>
  );
}
