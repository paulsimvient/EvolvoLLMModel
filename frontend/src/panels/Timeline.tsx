import ReactECharts from "echarts-for-react";
import { useMemo } from "react";
import { useWorkbench } from "../store/workbenchStore";

export function Timeline() {
  const geo = useWorkbench((s) => s.geo);
  const mathJob = useWorkbench((s) => s.mathJob);
  const bottomHeight = useWorkbench((s) => s.bottomHeight);
  const setBottomHeight = useWorkbench((s) => s.setBottomHeight);
  const seek = useWorkbench((s) => s.seek);

  const speedSeries = useMemo(() => {
    if (!geo) return [];
    return geo.particles.features.map((f) => Number(f.properties?.field_speed ?? 0));
  }, [geo]);

  const meanSpeed =
    speedSeries.length > 0
      ? speedSeries.reduce((a, b) => a + b, 0) / speedSeries.length
      : 0;

  const option = useMemo(
    () => ({
      backgroundColor: "transparent",
      textStyle: { color: "#8b9aab", fontFamily: "IBM Plex Sans" },
      grid: { left: 40, right: 16, top: 28, bottom: 28 },
      title: {
        text: "Independent clocks — geographic frames ≠ OpenEvolve generations",
        left: 8,
        top: 4,
        textStyle: { color: "#8b9aab", fontSize: 11, fontWeight: 500 },
      },
      tooltip: { trigger: "axis" },
      xAxis: {
        type: "category",
        data: speedSeries.map((_, i) => i),
        name: "particle idx",
        axisLabel: { show: false },
      },
      yAxis: {
        type: "value",
        name: "field |v|",
        splitLine: { lineStyle: { color: "#243040" } },
      },
      series: [
        {
          name: "synthetic field speed",
          type: "bar",
          data: speedSeries,
          itemStyle: { color: "#3d7ea6" },
          barWidth: 3,
        },
      ],
    }),
    [speedSeries],
  );

  const metrics =
    mathJob && typeof mathJob === "object" && "metrics" in mathJob
      ? (mathJob.metrics as Record<string, number>)
      : mathJob && typeof mathJob === "object" && "combined_score" in mathJob
        ? (mathJob as Record<string, number>)
        : null;

  return (
    <section className="timeline" style={{ height: bottomHeight }}>
      <div
        className="timeline-resize"
        onMouseDown={(e) => {
          e.preventDefault();
          const startY = e.clientY;
          const startH = bottomHeight;
          const onMove = (ev: MouseEvent) => {
            setBottomHeight(Math.max(140, Math.min(420, startH + (startY - ev.clientY))));
          };
          const onUp = () => {
            window.removeEventListener("mousemove", onMove);
            window.removeEventListener("mouseup", onUp);
          };
          window.addEventListener("mousemove", onMove);
          window.addEventListener("mouseup", onUp);
        }}
      />
      <div className="timeline-tracks">
        <div className="track">
          <div className="track-label">Geographic frames</div>
          <input
            type="range"
            min={0}
            max={Math.max(0, (geo?.frame_count ?? 1) - 1)}
            value={geo?.step_index ?? 0}
            onChange={(e) => void seek(Number(e.target.value))}
          />
          <span className="mono">
            {geo?.step_index ?? 0}/{Math.max(0, (geo?.frame_count ?? 1) - 1)} · mean |v|{" "}
            {meanSpeed.toFixed(3)} m/s
          </span>
        </div>
        <div className="track">
          <div className="track-label">OpenEvolve / math</div>
          <span className="mono">
            {metrics
              ? `combined=${Number(metrics.combined_score ?? metrics.value ?? 0).toFixed(4)}`
              : "no active math evaluation on this clock"}
          </span>
        </div>
      </div>
      <div className="timeline-chart">
        <ReactECharts option={option} style={{ height: "100%", width: "100%" }} />
      </div>
    </section>
  );
}
