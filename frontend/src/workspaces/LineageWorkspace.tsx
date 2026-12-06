/**
 * Increment 4 — Program lineage workspace placeholder.
 * Full lineage UI lands in the Increment 4 commit after Evolution is verified.
 * Safe read-only inventory only; source is never executed.
 */
export function LineageWorkspace() {
  return (
    <div className="lineage-workspace">
      <aside className="panel left">
        <h2>Program lineage</h2>
        <p className="hint">
          OpenEvolve artifact inspection (HOLD — source not executed). Loading Increment 4
          workspace…
        </p>
      </aside>
      <section className="lineage-main">
        <p className="hint">Use Analysis workspace for current read-only lineage inventory summary.</p>
      </section>
      <aside className="panel right">
        <h2>Model inspector</h2>
        <pre className="inspector-body">{JSON.stringify({ source_executed: false }, null, 2)}</pre>
      </aside>
    </div>
  );
}
