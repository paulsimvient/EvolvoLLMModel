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
import type { GeoState } from "../api/client";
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

function applyFrame(
  map: MapLibreMap,
  geo: GeoState,
  selectionId: string | null,
  sig: globalThis.Map<string, string>,
) {
  if (!map.isStyleLoaded()) return;
  const step = geo.step_index;
  upsertGeoJsonSource(map, "field", geo.field as FeatureCollection, `field-${step}`, sig);
  upsertGeoJsonSource(
    map,
    "landmask",
    (geo.landmask || EMPTY) as FeatureCollection,
    `land-${step}`,
    sig,
  );
  upsertGeoJsonSource(map, "boundary", geo.boundary as FeatureCollection, "boundary-0", sig);
  upsertGeoJsonSource(map, "trails", geo.trails as FeatureCollection, `trails-${step}`, sig);
  upsertGeoJsonSource(
    map,
    "particles",
    geo.particles as FeatureCollection,
    `particles-${step}`,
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
    upsertGeoJsonSource(map, "selected", fc, `sel-${selectionId}-${step}`, sig);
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
          0.25,
          "#0a2a3a",
          0.55,
          MARITIME.envObs,
          1.0,
          "#a8e6dc",
        ],
        "fill-opacity": 0.42,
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
        "circle-radius": 4.5,
        "circle-color": MARITIME.particle,
        "circle-stroke-width": 1,
        "circle-stroke-color": MARITIME.deepOcean,
        "circle-opacity": 0.95,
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
  const selectionRef = useRef<string | null>(null);

  const geo = useWorkbench((s) => s.geo);
  const layers = useWorkbench((s) => s.layers);
  const selection = useWorkbench((s) => s.selection);
  const selectParticle = useWorkbench((s) => s.selectParticle);
  const [useCanvas, setUseCanvas] = useState(false);

  geoRef.current = geo;
  selectionRef.current = selection.kind === "particle" ? selection.id : null;

  useEffect(() => {
    const node = containerRef.current;
    if (!node || mapRef.current) return;

    const center = DEFAULT_CENTER;
    let cancelled = false;

    const map = new MapLibreMap({
      container: node,
      style: "https://demotiles.maplibre.org/style.json",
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
          applyFrame(map, frame, selectionRef.current, sigRef.current);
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
              applyFrame(map, body, selectionRef.current, sigRef.current);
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
    map.on("click", (e: MapMouseEvent) => {
      if (!map.getLayer("particles-circle")) return;
      const feats = map.queryRenderedFeatures(e.point, { layers: ["particles-circle"] });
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
  }, [selectParticle]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !geo || !layersReady.current) return;
    applyFrame(map, geo, selection.kind === "particle" ? selection.id : null, sigRef.current);
  }, [geo, selection]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !layersReady.current) return;
    setLayerVisible(map, "field-fill", layers.field);
    setLayerVisible(map, "land-fill", layers.landmask);
    setLayerVisible(map, "land-outline", layers.landmask);
    setLayerVisible(map, "boundary-line", layers.boundary);
    setLayerVisible(map, "trails-line", layers.trails);
    setLayerVisible(map, "particles-circle", layers.particles);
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
        SYNTHETIC Kuroshima Channel lab — not measured real-world data · EPSG:4326 /
        EPSG:32653
        {useCanvas ? " · canvas fallback active" : ""}
      </div>
    </div>
  );
}
