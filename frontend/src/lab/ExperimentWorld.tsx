import ReactECharts from "echarts-for-react";
import { useMemo,useState } from "react";
import {ResidualWorld} from "./viewport/ResidualWorld";
import { MapWorkbench } from "../map/MapWorkbench";
import { LeftConfig } from "../panels/LeftConfig";
import { Inspector } from "../panels/Inspector";
import { Timeline } from "../panels/Timeline";
import { ExperimentNarrative } from "../components/SciSection";
import type { ProtocolId, RepExperiment, RepresentationSelection } from "./types";

function RepresentationWorld({ experiment,selection,onSelect }: { experiment: RepExperiment | null;selection?:RepresentationSelection;onSelect?:(s:RepresentationSelection)=>void }) {
  const [view,setView]=useState<"curve"|"residual">("curve");
  const option = useMemo(() => {
    const train = experiment?.training_observations || [];
    const held = experiment?.held_out_observations || [];
    const fitA = experiment?.fits?.find((f) => f.representation_id === "A");
    const fitB = experiment?.fits?.find((f) => f.representation_id === "B");
    const xs = Array.from({ length: 81 }, (_, i) => -2.5 + i * (5 / 80));
    const truth = xs.map((x) => x * x);
    const curveA = fitA ? xs.map((x) => fitA.a + fitA.b * x) : [];
    const curveB = fitB ? xs.map((x) => fitB.a + fitB.b * x * x) : [];
    return {
      backgroundColor: "transparent",
      title: {
        text: "Problem World — synthetic y = x² with representations A and B",
        textStyle: { color: "#9db2c6", fontSize: 13 },
      },
      tooltip: { trigger: "axis" },
      legend: { textStyle: { color: "#9db2c6" }, data: ["Truth", "A: a+bx", "B: a+b x²", "Train", "Held-out"] },
      grid: { left: 48, right: 24, top: 56, bottom: 40 },
      xAxis: { type: "value", name: "x", min: -2.6, max: 2.6 },
      yAxis: { type: "value", name: "y" },
      series: [
        { name: "Truth", type: "line", showSymbol: false, data: xs.map((x, i) => [x, truth[i]]), lineStyle: { width: 2, color: "#69BDB0" } },
        { name: "A: a+bx", type: "line", showSymbol: false, data: xs.map((x, i) => [x, curveA[i]]), lineStyle: { width: selection?.model==="A"?3:1.5, opacity:selection?.model==="B"?.5:1,color: "#e36b70", type: "dashed" } },
        { name: "B: a+b x²", type: "line", showSymbol: false, data: xs.map((x, i) => [x, curveB[i]]), lineStyle: { width: selection?.model==="B"?3:1.5, opacity:selection?.model==="A"?.5:1,color: "#559dff" } },
        { name: "Train", type: "scatter", data: train.map((o,i) => ({value:[o.x,o.y],symbolSize:selection?.observation?.split==="training"&&selection.observation.index===i?18:10})), itemStyle: { color: "#e9c67e" } },
        { name: "Held-out", type: "scatter", data: held.map((o,i) => ({value:[o.x,o.y],symbolSize:selection?.observation?.split==="held_out"&&selection.observation.index===i?18:10})), itemStyle: { color: "#c58cff" } },
      ],
    };
  }, [experiment,selection]);

  return (
    <section className="lab-world" data-testid="lab-world-representation">
      <ExperimentNarrative
        question="How does changing computational structure change error under matched parameter counts?"
        computing="Ordinary least squares for A(x)=a+bx and B(x)=a+b x² on synthetic y=x²."
        observe="Truth curve, training and held-out observations, and fitted representation overlays."
        supports="Sealed RMSE comparison with independent stdlib recomputation."
        unknown="Evolutionary discovery of B; robot or geographic control (none)."
      />
      <div className="world-view-controls"><button type="button" className="secondary" aria-pressed={view==="curve"} onClick={()=>setView("curve")}>Fit curves</button><button type="button" className="secondary" data-testid="rep-residual-view" disabled={!experiment||!selection||!onSelect} aria-pressed={view==="residual"} onClick={()=>setView("residual")}>3D residuals</button></div>
      {view==="residual"&&experiment&&selection&&onSelect?<ResidualWorld experiment={experiment} selection={selection} onSelect={onSelect}/>:<div className="lab-chart-panel">
        {experiment ? (
          <ReactECharts notMerge option={option} style={{ height: "100%", width: "100%" }} onEvents={{click:(p:{seriesName?:string;dataIndex?:number})=>{if(selection&&onSelect&&typeof p.dataIndex==="number"&&(p.seriesName==="Train"||p.seriesName==="Held-out"))onSelect({...selection,observation:{split:p.seriesName==="Train"?"training":"held_out",index:p.dataIndex}});}}}/>
        ) : (
          <p className="hint" data-testid="lab-world-empty">Run or load a representation experiment to populate the problem World.</p>
        )}
      </div>}
    </section>
  );
}

export function ExperimentWorld({
  protocol,
  experiment,selection,onSelect,
}: {
  protocol: ProtocolId;
  experiment: RepExperiment | null;
  selection?:RepresentationSelection;
  onSelect?:(s:RepresentationSelection)=>void;
}) {
  if (protocol === "representation") {
    return <RepresentationWorld experiment={experiment} selection={selection} onSelect={onSelect} />;
  }
  if (protocol === "geographic") {
    return (
      <>
        <ExperimentNarrative
          question="How does a documented synthetic environmental current transport passive particles?"
          computing="Euler–Maruyama advection–diffusion of immutable particle observations."
          observe="Live tracer positions, selected trajectories, synthetic current field."
          supports="Recorded positions and documented synthetic assumptions."
          unknown="Real-world estuary transport; any link to evolved program control (none)."
        />
        <div className="main-grid">
          <LeftConfig />
          <MapWorkbench />
          <Inspector />
        </div>
        <Timeline />
      </>
    );
  }
  if (protocol === "collective") {
    return (
      <p className="hint lab-world-note" data-testid="lab-world-collective-note">
        Collective protocol World is the information network — open Computational Engineering for the interactive Agents surface.
      </p>
    );
  }
  if (protocol === "evolution") {
    return (
      <p className="hint lab-world-note" data-testid="lab-world-evolution-note">
        SciPy search World is the objective landscape — open Computational Engineering for the Evolution laboratory.
      </p>
    );
  }
  if (protocol === "lineage") {
    return (
      <p className="hint lab-world-note" data-testid="lab-world-lineage-note">
        Lineage World is structural and inert — archived OpenEvolve programs are never executed (HOLD).
      </p>
    );
  }
  return (
    <section className="lab-world" data-testid="lab-world-sensing">
      <ExperimentNarrative
        question="How does correlated measurement noise change the accuracy of an arithmetic mean?"
        computing="Analytical and synthetic stationary instrument protocol (eight channels)."
        observe="Documented theoretical RMSE for independent vs common-mode noise."
        supports="Existing sensing benchmark mathematics; not a robot controller."
        unknown="Calibrated physical sensors; geographic placement."
      />
      <div className="lab-sensing-card" data-testid="lab-sensing-card">
        <h3>Information quality versus quantity</h3>
        <p>Theoretical error of the arithmetic mean of eight instruments (σ = 1°C):</p>
        <div className="collective-metrics">
          <div><small>Independent measurement noise</small><strong>0.354°C</strong></div>
          <div><small>75% correlated measurement noise</small><strong>0.884°C</strong></div>
        </div>
        <p className="hint">Analytical expectations from the stationary sensing protocol. Not evolved program control of instruments.</p>
      </div>
    </section>
  );
}
