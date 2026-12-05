import { useEffect, useRef } from "react";
import type { GeoState } from "../api/client";

/** 2D canvas renderer used when MapLibre style fails to load. */
export function CanvasFallback({
  geo,
  selectedId,
}: {
  geo: GeoState | null;
  selectedId: string | null;
}) {
  const ref = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas || !geo) return;
    const parent = canvas.parentElement;
    if (!parent) return;
    const w = parent.clientWidth;
    const h = parent.clientHeight;
    if (w < 10 || h < 10) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    canvas.style.width = `${w}px`;
    canvas.style.height = `${h}px`;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const center = geo.study_center || { lon: 133.2, lat: 34.4 };
    // Approx degrees spanned at estuary zoom (~25km box)
    const spanLon = 0.28;
    const spanLat = 0.18;
    const project = (lon: number, lat: number) => {
      const x = ((lon - (center.lon - spanLon / 2)) / spanLon) * w;
      const y = (1 - (lat - (center.lat - spanLat / 2)) / spanLat) * h;
      return [x, y] as const;
    };

    ctx.fillStyle = "#15202b";
    ctx.fillRect(0, 0, w, h);

    // Field cells
    for (const f of geo.field.features) {
      const g = f.geometry as { type: string; coordinates: number[][][] };
      if (g.type !== "Polygon") continue;
      const ring = g.coordinates[0];
      if (!ring?.length) continue;
      const speed = Number((f.properties as { speed?: number })?.speed ?? 0);
      const t = Math.max(0, Math.min(1, speed));
      ctx.fillStyle = `rgba(61, 156, 240, ${0.12 + t * 0.35})`;
      ctx.beginPath();
      ring.forEach(([lon, lat], i) => {
        const [x, y] = project(lon, lat);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.fill();
    }

    // Boundary
    for (const f of geo.boundary.features) {
      const g = f.geometry as { type: string; coordinates: number[][][] };
      if (g.type !== "Polygon") continue;
      const ring = g.coordinates[0];
      ctx.strokeStyle = "#c9d6e5";
      ctx.setLineDash([4, 3]);
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ring.forEach(([lon, lat], i) => {
        const [x, y] = project(lon, lat);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Trails
    ctx.strokeStyle = "rgba(126, 184, 218, 0.7)";
    ctx.lineWidth = 1.2;
    for (const f of geo.trails.features) {
      const g = f.geometry as { type: string; coordinates: number[][] };
      if (g.type !== "LineString") continue;
      const coords = g.coordinates;
      if (coords.length < 2) continue;
      ctx.beginPath();
      coords.forEach(([lon, lat], i) => {
        const [x, y] = project(lon, lat);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
    }

    // Particles
    for (const f of geo.particles.features) {
      const g = f.geometry as { type: string; coordinates: number[] };
      if (g.type !== "Point") continue;
      const [lon, lat] = g.coordinates;
      const [x, y] = project(lon, lat);
      const id = String((f.properties as { particle_id?: string })?.particle_id ?? "");
      const selected = id && id === selectedId;
      ctx.beginPath();
      ctx.arc(x, y, selected ? 7 : 4, 0, Math.PI * 2);
      ctx.fillStyle = selected ? "#e6b84d" : "#ffffff";
      ctx.fill();
      ctx.strokeStyle = "#0b1218";
      ctx.lineWidth = 1;
      ctx.stroke();
    }

    ctx.fillStyle = "#8b9aab";
    ctx.font = "12px IBM Plex Sans, sans-serif";
    ctx.fillText(
      `Canvas fallback · step ${geo.step_index} · ${geo.particles.features.length} particles`,
      12,
      h - 14,
    );
  }, [geo, selectedId]);

  return <canvas ref={ref} className="canvas-fallback" />;
}
