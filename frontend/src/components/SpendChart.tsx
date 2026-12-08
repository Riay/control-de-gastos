import { useEffect, useRef, useState } from "react";

import { money0 } from "../lib/format";

type Props = { actual: number[]; anterior: number[]; dias: number; label: string };

/** Gasto acumulado del mes contra el mes anterior. SVG propio que se ajusta al ancho del contenedor. */
export function SpendChart({ actual, anterior, dias, label }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(320);
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(280, Math.round(e!.contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const h = 200;
  const pad = { l: 66, r: 12, t: 10, b: 24 };
  const max = Math.max(1, ...actual, ...anterior) * 1.1;
  const x = (i: number) => pad.l + (i / Math.max(1, dias - 1)) * (w - pad.l - pad.r);
  const y = (v: number) => pad.t + (1 - v / max) * (h - pad.t - pad.b);
  // Curva suave (Catmull-Rom → Bézier) para que se lea como tendencia.
  const path = (s: number[]) => {
    const pts = s.map((v, i) => [x(i), y(v)] as const);
    return pts
      .map((p2, i) => {
        if (i === 0) return `M${p2[0]},${p2[1]}`;
        const p0 = pts[i - 2] ?? pts[i - 1]!;
        const p1 = pts[i - 1]!;
        const p3 = pts[i + 1] ?? p2;
        const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
        const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
        return `C${c1[0]},${c1[1]} ${c2[0]},${c2[1]} ${p2[0]},${p2[1]}`;
      })
      .join("");
  };
  const ticks = [0, 0.5, 1].map((f) => (max * f) / 1.1);
  const xs = [1, 8, 15, 22, dias];

  return (
    <div ref={box} className="chart-box">
      <svg className="chart spend" width={w} height={h} role="img" aria-label={label}>
        {ticks.map((t) => (
          <g key={t}>
            <line className="grid" x1={pad.l} x2={w - pad.r} y1={y(t)} y2={y(t)} />
            <text x={pad.l - 8} y={y(t) + 4} textAnchor="end">
              {money0(t).replace(/\.00$/, "")}
            </text>
          </g>
        ))}
        {xs.map((d) => (
          <text key={d} x={x(d - 1)} y={h - 6} textAnchor="middle">
            {d}
          </text>
        ))}
        {anterior.length > 1 && <path className="prev" d={path(anterior)} />}
        {actual.length > 1 && (
          <>
            <path className="area" d={`${path(actual)}L${x(actual.length - 1)},${y(0)}L${x(0)},${y(0)}Z`} />
            <path className="line" d={path(actual)} />
            <circle className="dot" cx={x(actual.length - 1)} cy={y(actual.at(-1)!)} r={4} />
          </>
        )}
      </svg>
    </div>
  );
}
