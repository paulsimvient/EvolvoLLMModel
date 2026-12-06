import type { ReactNode } from "react";

/** Structured scientific field list — not a raw JSON dump. */
export function SciSection({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="sci-section">
      <h3>{title}</h3>
      <dl className="sci-dl">{children}</dl>
    </section>
  );
}

export function SciRow({
  label,
  value,
  mono,
  hint,
}: {
  label: string;
  value: ReactNode;
  mono?: boolean;
  hint?: string;
}) {
  return (
    <div className="sci-row">
      <dt>{label}</dt>
      <dd className={mono ? "mono" : undefined}>
        {value == null || value === "" ? <span className="muted">unavailable</span> : value}
        {hint ? <div className="hint">{hint}</div> : null}
      </dd>
    </div>
  );
}

export function ExperimentNarrative({
  question,
  computing,
  observe,
  supports,
  unknown,
}: {
  question: string;
  computing: string;
  observe: string;
  supports: string;
  unknown: string;
}) {
  return (
    <aside className="experiment-narrative" data-testid="experiment-narrative">
      <div className="narrative-q">
        <span className="narrative-label">Research question</span>
        <p>{question}</p>
      </div>
      <div className="narrative-grid">
        <div>
          <span className="narrative-label">Computed</span>
          <p>{computing}</p>
        </div>
        <div>
          <span className="narrative-label">You can observe</span>
          <p>{observe}</p>
        </div>
        <div>
          <span className="narrative-label">Evidence supports</span>
          <p>{supports}</p>
        </div>
        <div>
          <span className="narrative-label">Remains unknown</span>
          <p>{unknown}</p>
        </div>
      </div>
    </aside>
  );
}
