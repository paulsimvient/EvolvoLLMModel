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

/** Maritime color tokens (directive §6). */
export const MARITIME = {
  deepOcean: "#020913",
  secondaryWater: "#06111D",
  land: "#293238",
  coastline: "#53616A",
  labels: "#8795A4",
  blueTeam: "#559DFF",
  redTeam: "#E36B70",
  selected: "#E9C77A",
  envObs: "#69BDB0",
  particle: "#D7E6F5",
} as const;

/** Guaranteed local dark maritime basemap — no external tiles required. */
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
