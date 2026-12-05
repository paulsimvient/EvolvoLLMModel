import ReactECharts from "echarts-for-react";
import { useMemo } from "react";
import { useWorkbench } from "../store/workbenchStore";

export function Timeline() {
  const geo = useWorkbench((s) => s.geo);
  const mathJob = useWorkbench((s) => s.mathJob);
  const competition = useWorkbench((s) => s.competition);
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

  const errorOption = useMemo(() => {
    const timeline = competition?.error_timeline;
    if (!timeline || timeline.length === 0) {
      return {
        backgroundColor: "transparent",
        title: {
          text: "Prediction error vs lead time — run Blue/Red comparison (no invented values)",
          left: 8,
          top: 4,
          textStyle: { color: "#8b9aab", fontSize: 11, fontWeight: 500 },
        },
        xAxis: { type: "category", data: [] },
        yAxis: { type: "value", name: "RMSE m/s" },
        series: [],
      };
    }
    const leads = timeline.map((r) => Number(r.lead_s));
    return {
      backgroundColor: "transparent",
      textStyle: { color: "#8b9aab", fontFamily: "IBM Plex Sans" },
      grid: { left: 48, right: 16, top: 28, bottom: 28 },
      title: {
        text: "Prediction RMSE vs forecast lead (m/s) — Blue persistence · Red harmonic",
        left: 8,
        top: 4,
        textStyle: { color: "#8b9aab", fontSize: 11, fontWeight: 500 },
      },
      tooltip: { trigger: "axis" },
      legend: {
        data: ["Blue RMSE", "Red RMSE"],
        textStyle: { color: "#8b9aab" },
        right: 8,
        top: 2,
      },
      xAxis: {
        type: "category",
        data: leads.map((s) => `${Math.round(s)}s`),
        name: "lead",
      },
      yAxis: {
        type: "value",
        name: "RMSE m/s",
        splitLine: { lineStyle: { color: "#243040" } },
      },
      series: [
        {
          name: "Blue RMSE",
          type: "line",
          data: timeline.map((r) => r.blue_rmse),
          itemStyle: { color: "#559DFF" },
          connectNulls: false,
        },
        {
          name: "Red RMSE",
          type: "line",
          data: timeline.map((r) => r.red_rmse),
          itemStyle: { color: "#E36B70" },
          connectNulls: false,
        },
      ],
    };
  }, [competition]);

  const speedOption = useMemo(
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

  const chartOption = competition?.error_timeline?.length ? errorOption : speedOption;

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
        <ReactECharts option={chartOption} style={{ height: "100%", width: "100%" }} />
      </div>
    </section>
  );
}
