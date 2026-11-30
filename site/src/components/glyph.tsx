import { COLORS, SHAPES, typeName } from "@/lib/world";

const CELL = 24;

/** One object type, centered at (cx, cy), as the world draws it: a colored shape. */
export function Glyph({ t, cx, cy, size = CELL, neutral = false }: { t: number; cx: number; cy: number; size?: number; neutral?: boolean }) {
  const fill = neutral ? "var(--ink-3)" : `var(--obj-${COLORS[Math.floor(t / 4)]})`;
  const s = size * 0.3;
  const shape = SHAPES[t % 4];
  const title = <title>{neutral ? shape : typeName(t)}</title>;
  if (shape === "circle")
    return (
      <circle cx={cx} cy={cy} r={s} fill={fill}>
        {title}
      </circle>
    );
  if (shape === "square")
    return (
      <rect x={cx - s * 0.9} y={cy - s * 0.9} width={s * 1.8} height={s * 1.8} fill={fill}>
        {title}
      </rect>
    );
  if (shape === "triangle")
    return (
      <polygon points={`${cx},${cy - s * 1.05} ${cx + s * 1.1},${cy + s * 0.85} ${cx - s * 1.1},${cy + s * 0.85}`} fill={fill}>
        {title}
      </polygon>
    );
  return (
    <polygon points={`${cx},${cy - s * 1.25} ${cx + s},${cy} ${cx},${cy + s * 1.25} ${cx - s},${cy}`} fill={fill}>
      {title}
    </polygon>
  );
}
