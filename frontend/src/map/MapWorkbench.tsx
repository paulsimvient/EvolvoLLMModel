import { useEffect, useRef, useState } from "react";
import type { Feature, FeatureCollection } from "geojson";
import {
  AttributionControl,
  Map as MapLibreMap,
  NavigationControl,
  ScaleControl,
  type MapLayerMouseEvent,
  type MapMouseEvent,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import type { CompetitionResult, GeoState } from "../api/client";
import { useWorkbench } from "../store/workbenchStore";
import { CanvasFallback } from "./CanvasFallback";
import {
  LOCAL_FALLBACK_STYLE,
  MARITIME,
  setLayerVisible,
  upsertGeoJsonSource,
} from "./geoJsonSource";

const EMPTY: FeatureCollection = { type: "FeatureCollection", features: [] };
const DEFAULT_CENTER: [number, number] = [133.2, 34.4];

function filterTrails(
  trails: FeatureCollection,
  selectionId: string | null,
  trailsMode: "selected" | "all",
): FeatureCollection {
  if (trailsMode === "all" || !selectionId) {
    if (trailsMode === "selected" && !selectionId) {
      return EMPTY;
    }
    return trails;
  }
  return {
    type: "FeatureCollection",
    features: (trails.features || []).filter(
      (f) => f.properties && f.properties.particle_id === selectionId,
    ),
  };
}

function applyFrame(
  map: MapLibreMap,
  geo: GeoState,
  selectionId: string | null,
  competition: CompetitionResult | null,
  sig: globalThis.Map<string, string>,
  trailsMode: "selected" | "all" = "selected",
) {
  if (!map.isStyleLoaded()) return;
  const step = geo.step_index;
  const exp = geo.experiment_id || "exp";
  const mode = geo.mode || "live";
  upsertGeoJsonSource(
    map,
    "field",
    geo.field as FeatureCollection,
    `field-${exp}-${mode}-${step}`,
    sig,
  );
  upsertGeoJsonSource(
    map,
    "landmask",
    (geo.landmask || EMPTY) as FeatureCollection,
    `land-${exp}`,
    sig,
  );
  upsertGeoJsonSource(map, "boundary", geo.boundary as FeatureCollection, `boundary-${exp}`, sig);
  const trailsFiltered = filterTrails(
    (geo.trails || EMPTY) as FeatureCollection,
    selectionId,
    trailsMode,
  );
  upsertGeoJsonSource(
    map,
    "trails",
    trailsFiltered,
    `trails-${exp}-${mode}-${step}-${trailsMode}-${selectionId || "none"}`,
    sig,
  );
  upsertGeoJsonSource(
    map,
    "particles",
    geo.particles as FeatureCollection,
    `particles-${exp}-${mode}-${step}`,
    sig,
  );

  const stamp = competition
    ? `c-${competition.competition_id || competition.experiment_id}-${competition.t_forecast_s}-${competition.n_obs}`
    : "c-none";
  upsertGeoJsonSource(
    map,
    "observations",
    (competition?.observations || EMPTY) as FeatureCollection,
    stamp,
    sig,
  );
  upsertGeoJsonSource(
    map,
    "pred-blue",
    (competition?.predictions_blue || EMPTY) as FeatureCollection,
    stamp,
    sig,
  );
  upsertGeoJsonSource(
    map,
    "pred-red",
    (competition?.predictions_red || EMPTY) as FeatureCollection,
    stamp,
    sig,
  );
  upsertGeoJsonSource(
    map,
    "residuals",
    (competition?.residuals || EMPTY) as FeatureCollection,
    stamp,
    sig,
  );

  if (selectionId) {
    const feat = geo.particles.features.find(
      (f) => f.properties && f.properties.particle_id === selectionId,
    );
    const fc: FeatureCollection = {
      type: "FeatureCollection",
      features: feat ? [feat as Feature] : [],
    };
    upsertGeoJsonSource(map, "selected", fc, `sel-${exp}-${selectionId}-${step}`, sig);
  } else {
    upsertGeoJsonSource(map, "selected", EMPTY, "sel-none", sig);
  }
}

function addSimLayers(map: MapLibreMap, sig: globalThis.Map<string, string>) {
  upsertGeoJsonSource(map, "field", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "landmask", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "boundary", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "trails", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "particles", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "observations", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "pred-blue", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "pred-red", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "residuals", EMPTY, "init", sig);
  upsertGeoJsonSource(map, "selected", EMPTY, "init", sig);

  if (!map.getLayer("field-fill")) {
    map.addLayer({
      id: "field-fill",
      type: "fill",
      source: "field",
      paint: {
        "fill-color": [
          "interpolate",
          ["linear"],
          ["get", "speed"],
          0,
          MARITIME.secondaryWater,
          0.35,
          "#0a2836",
          0.7,
          MARITIME.envField,
          1.2,
          "#2f6f7e",
        ],
        "fill-opacity": 0.28,
      },
    });
  }
  if (!map.getLayer("land-fill")) {
    map.addLayer({
      id: "land-fill",
      type: "fill",
      source: "landmask",
      paint: {
        "fill-color": MARITIME.land,
        "fill-opacity": 0.92,
      },
    });
  }
  if (!map.getLayer("land-outline")) {
    map.addLayer({
      id: "land-outline",
      type: "line",
      source: "landmask",
      paint: {
        "line-color": MARITIME.coastline,
        "line-width": 1.2,
      },
    });
  }
  if (!map.getLayer("boundary-line")) {
    map.addLayer({
      id: "boundary-line",
      type: "line",
      source: "boundary",
      paint: {
        "line-color": MARITIME.labels,
        "line-width": 1.4,
        "line-dasharray": [2, 2],
      },
    });
  }
  if (!map.getLayer("trails-line")) {
    map.addLayer({
      id: "trails-line",
      type: "line",
      source: "trails",
      paint: {
        "line-color": MARITIME.envObs,
        "line-width": 1.3,
        "line-opacity": 0.65,
      },
    });
  }
  if (!map.getLayer("particles-circle")) {
    map.addLayer({
      id: "particles-circle",
      type: "circle",
      source: "particles",
      paint: {
        "circle-radius": [
          "case",
          ["==", ["get", "entity_category"], "passive_tracer"],
          5,
          4.5,
        ],
        "circle-color": MARITIME.particle,
        "circle-stroke-width": 1.25,
        "circle-stroke-color": MARITIME.particleStroke,
        "circle-opacity": 0.92,
      },
    });
  }
  if (!map.getLayer("obs-circle")) {
    map.addLayer({
      id: "obs-circle",
      type: "circle",
      source: "observations",
      paint: {
        "circle-radius": 5,
        "circle-color": MARITIME.envObs,
        "circle-stroke-width": 1,
        "circle-stroke-color": MARITIME.deepOcean,
      },
    });
  }
  if (!map.getLayer("pred-blue-circle")) {
    map.addLayer({
      id: "pred-blue-circle",
      type: "circle",
      source: "pred-blue",
      paint: {
        "circle-radius": 4,
        "circle-color": MARITIME.blueTeam,
        "circle-opacity": 0.85,
        "circle-stroke-width": 1,
        "circle-stroke-color": MARITIME.deepOcean,
      },
    });
  }
  if (!map.getLayer("pred-red-circle")) {
    map.addLayer({
      id: "pred-red-circle",
      type: "circle",
      source: "pred-red",
      paint: {
        "circle-radius": 4,
        "circle-color": MARITIME.redTeam,
        "circle-opacity": 0.85,
        "circle-stroke-width": 1,
        "circle-stroke-color": MARITIME.deepOcean,
      },
    });
  }
  if (!map.getLayer("residual-circle")) {
    map.addLayer({
      id: "residual-circle",
      type: "circle",
      source: "residuals",
      paint: {
        "circle-radius": [
          "interpolate",
          ["linear"],
          ["get", "residual_m_s"],
          0,
          3,
          0.5,
          8,
          1.2,
          14,
        ],
        "circle-color": [
          "match",
          ["get", "team"],
          "blue",
          MARITIME.blueTeam,
          "red",
          MARITIME.redTeam,
          MARITIME.labels,
        ],
        "circle-opacity": 0.35,
        "circle-stroke-width": 1,
        "circle-stroke-color": MARITIME.labels,
      },
    });
  }
  if (!map.getLayer("selected-circle")) {
    map.addLayer({
      id: "selected-circle",
      type: "circle",
      source: "selected",
      paint: {
        "circle-radius": 9,
        "circle-color": MARITIME.selected,
        "circle-opacity": 0.3,
        "circle-stroke-width": 2,
        "circle-stroke-color": MARITIME.selected,
      },
    });
  }
}

export function MapWorkbench() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const sigRef = useRef(new globalThis.Map<string, string>());
  const layersReady = useRef(false);
  const geoRef = useRef<GeoState | null>(null);
  const competitionRef = useRef<CompetitionResult | null>(null);
  const selectionRef = useRef<string | null>(null);
  const trailsModeRef = useRef<"selected" | "all">("selected");

  const geo = useWorkbench((s) => s.geo);
  const competition = useWorkbench((s) => s.competition);
  const layers = useWorkbench((s) => s.layers);
  const selection = useWorkbench((s) => s.selection);
  const trailsMode = useWorkbench((s) => s.trailsMode);
  const selectParticle = useWorkbench((s) => s.selectParticle);
  const selectCompetitionFeature = useWorkbench((s) => s.selectCompetitionFeature);
  const [useCanvas, setUseCanvas] = useState(false);

  geoRef.current = geo;
  competitionRef.current = competition;
  selectionRef.current = selection.kind === "particle" ? selection.id : null;
  trailsModeRef.current = trailsMode;

  useEffect(() => {
    const node = containerRef.current;
    if (!node || mapRef.current) return;

    const center = DEFAULT_CENTER;
    let cancelled = false;

    // Local dark maritime basemap — demotiles introduce light/peach land that
    // conflicts with the scientific cartography and obscure the lab domain.
    const map = new MapLibreMap({
      container: node,
      style: LOCAL_FALLBACK_STYLE as never,
      center,
      zoom: 10.2,
      pitch: 0,
      bearing: 0,
      maxPitch: 0,
      attributionControl: false,
      fadeDuration: 0,
    });

    map.addControl(new NavigationControl({ visualizePitch: false }), "bottom-right");
    map.addControl(new ScaleControl({ maxWidth: 100, unit: "metric" }), "bottom-left");
    map.addControl(new AttributionControl({ compact: true }), "bottom-left");

    const finishReady = () => {
      if (cancelled || layersReady.current) return;
      try {
        // Darken demotiles background if present.
        if (map.getLayer("background")) {
          map.setPaintProperty("background", "background-color", MARITIME.deepOcean);
        }
        addSimLayers(map, sigRef.current);
        layersReady.current = true;
        setUseCanvas(false);
        const frame = geoRef.current;
        if (frame) {
          applyFrame(
            map,
            frame,
            selectionRef.current,
            competitionRef.current,
            sigRef.current,
            trailsModeRef.current,
          );
          if (frame.study_center) {
            map.jumpTo({
              center: [frame.study_center.lon, frame.study_center.lat],
              zoom: 10.2,
              pitch: 0,
            });
          }
        } else {
          void fetch("/api/geo/state")
            .then((r) => r.json())
            .then((body: GeoState) => {
              if (cancelled) return;
              geoRef.current = body;
              applyFrame(
                map,
                body,
                selectionRef.current,
                competitionRef.current,
                sigRef.current,
                trailsModeRef.current,
              );
            })
            .catch(() => undefined);
        }
        map.resize();
      } catch (err) {
        console.error("EvoStrategy map layer init failed", err);
        setUseCanvas(true);
      }
    };

    map.on("load", finishReady);
    map.on("style.load", finishReady);
    map.on("error", (e) => {
      console.error("maplibre error", e && (e as { error?: Error }).error);
      if (!layersReady.current && map.getStyle() == null) {
        map.setStyle(LOCAL_FALLBACK_STYLE as never);
      }
    });

    map.on("click", "particles-circle", (e: MapLayerMouseEvent) => {
      const f = e.features?.[0];
      const id = (f?.properties?.particle_id as string) || null;
      void selectParticle(id);
    });
    map.on("click", "obs-circle", (e: MapLayerMouseEvent) => {
      const f = e.features?.[0];
      if (f?.properties) {
        selectCompetitionFeature("measurement", f.properties as Record<string, unknown>);
      }
    });
    const onPredClick = (e: MapLayerMouseEvent) => {
      const f = e.features?.[0];
      if (f?.properties) {
        selectCompetitionFeature("prediction", f.properties as Record<string, unknown>);
      }
    };
    map.on("click", "pred-blue-circle", onPredClick);
    map.on("click", "pred-red-circle", onPredClick);
    map.on("click", "residual-circle", onPredClick);
    map.on("click", (e: MapMouseEvent) => {
      if (!map.getLayer("particles-circle")) return;
      const layersHit = [
        "particles-circle",
        "obs-circle",
        "pred-blue-circle",
        "pred-red-circle",
        "residual-circle",
      ].filter((id) => map.getLayer(id));
      const feats = map.queryRenderedFeatures(e.point, { layers: layersHit });
      if (!feats.length) void selectParticle(null);
    });

    const ro = new ResizeObserver(() => {
      map.resize();
    });
    ro.observe(node);

    const boot = window.setInterval(() => {
      if (cancelled) return;
      if (map.isStyleLoaded()) {
        finishReady();
        window.clearInterval(boot);
      }
    }, 100);
    const fallbackTimer = window.setTimeout(() => {
      window.clearInterval(boot);
      if (!cancelled && !layersReady.current) {
        setUseCanvas(true);
      }
    }, 2500);

    mapRef.current = map;
    (window as unknown as { __evoMap?: MapLibreMap }).__evoMap = map;

    return () => {
      cancelled = true;
      window.clearInterval(boot);
      window.clearTimeout(fallbackTimer);
      ro.disconnect();
      map.remove();
      mapRef.current = null;
      layersReady.current = false;
      delete (window as unknown as { __evoMap?: MapLibreMap }).__evoMap;
    };
  }, [selectParticle, selectCompetitionFeature]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !geo || !layersReady.current) return;
    applyFrame(
      map,
      geo,
      selection.kind === "particle" ? selection.id : null,
      competition,
      sigRef.current,
      trailsMode,
    );
  }, [geo, selection, competition, trailsMode]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !layersReady.current) return;
    setLayerVisible(map, "field-fill", layers.field);
    setLayerVisible(map, "land-fill", layers.landmask);
    setLayerVisible(map, "land-outline", layers.landmask);
    setLayerVisible(map, "boundary-line", layers.boundary);
    setLayerVisible(map, "trails-line", layers.trails);
    setLayerVisible(map, "particles-circle", layers.particles);
    setLayerVisible(map, "obs-circle", layers.observations);
    setLayerVisible(map, "pred-blue-circle", layers.predictionsBlue);
    setLayerVisible(map, "pred-red-circle", layers.predictionsRed);
    setLayerVisible(map, "residual-circle", layers.residuals);
  }, [layers]);

  return (
    <div className="map-shell">
      <div
        ref={containerRef}
        className="map-canvas"
        style={{ visibility: useCanvas ? "hidden" : "visible" }}
      />
      {useCanvas && (
        <CanvasFallback
          geo={geo}
          selectedId={selection.kind === "particle" ? selection.id : null}
        />
      )}
      <div className="map-banner">
        SYNTHETIC Kuroshima Channel lab — fictional domain · schematic land is presentation-only ·
        EPSG:4326 / EPSG:32653
        {useCanvas ? " · canvas fallback active" : ""}
      </div>
      <div className="map-legend" data-testid="map-legend">
        <div className="legend-title">Legend</div>
        <div className="legend-row">
          <span className="swatch" style={{ background: MARITIME.land }} /> Schematic land (not in
          numerics)
        </div>
        <div className="legend-row">
          <span className="swatch" style={{ background: MARITIME.envField }} /> Synthetic current
          field
        </div>
        <div className="legend-row">
          <span className="swatch circle" style={{ background: MARITIME.particle }} /> Passive
          tracers
        </div>
        <div className="legend-row">
          <span className="swatch circle" style={{ background: MARITIME.selected }} /> Selected
          tracer
        </div>
        <div className="legend-row">
          <span className="swatch circle" style={{ background: MARITIME.blueTeam }} /> Blue
          prediction
        </div>
        <div className="legend-row">
          <span className="swatch circle" style={{ background: MARITIME.redTeam }} /> Red prediction
        </div>
        <div className="legend-note">
          Trails: {trailsMode === "selected" ? "selected tracer only" : "all tracers"}
        </div>
      </div>
    </div>
  );
}
