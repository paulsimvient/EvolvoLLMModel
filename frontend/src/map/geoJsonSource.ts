import type { FeatureCollection } from "geojson";
import type { GeoJSONSource, Map as MapLibreMap, StyleSpecification } from "maplibre-gl";

/** Signature-gated GeoJSON upsert (pattern inspired by CoAgentics D1.2; rewritten). */
export function upsertGeoJsonSource(
  map: MapLibreMap,
  id: string,
  featureCollection: FeatureCollection,
  signature: string,
  signatureMap: globalThis.Map<string, string>,
  options?: { promoteId?: string },
) {
  if (signatureMap.get(id) === signature && map.getSource(id)) {
    return;
  }
  signatureMap.set(id, signature);
  const source = map.getSource(id) as GeoJSONSource | undefined;
  if (source) {
    source.setData(featureCollection);
    return;
  }
  map.addSource(id, {
    type: "geojson",
    data: featureCollection,
    ...(options?.promoteId ? { promoteId: options.promoteId } : {}),
  });
}

export function setLayerVisible(map: MapLibreMap, layerId: string, visible: boolean) {
  if (!map.getLayer(layerId)) return;
  map.setLayoutProperty(layerId, "visibility", visible ? "visible" : "none");
}

/** Maritime color tokens (Increment 7 design system). */
export const MARITIME = {
  deepOcean: "#020913",
  secondaryWater: "#071522",
  land: "#303B40",
  coastline: "#59686F",
  labels: "#9DB2C6",
  panel: "#15212E",
  primaryText: "#DCE8F3",
  envField: "#428C9F",
  blueTeam: "#559DFF",
  redTeam: "#E36B70",
  selected: "#E9C67E",
  envObs: "#428C9F",
  particle: "#A8C4D8",
  particleStroke: "#020913",
} as const;

/** Guaranteed local dark maritime basemap — no external peach/light demotiles. */
export const LOCAL_FALLBACK_STYLE: StyleSpecification = {
  version: 8,
  name: "evostrategy-maritime-local",
  sources: {},
  layers: [
    {
      id: "background",
      type: "background",
      paint: { "background-color": MARITIME.deepOcean },
    },
  ],
};
