const AXES = [
  { key: "similarity_theme", label: "Theme" },
  { key: "similarity_ethical", label: "Ethical" },
  { key: "similarity_audience", label: "Audience" },
  { key: "similarity_industry", label: "Industry" },
  { key: "similarity_voice", label: "Voice" },
] as const;

type Scores = Record<(typeof AXES)[number]["key"], number>;

function point(cx: number, cy: number, radius: number, i: number): [number, number] {
  const angle = (Math.PI * 2 * i) / AXES.length - Math.PI / 2;
  return [cx + radius * Math.cos(angle), cy + radius * Math.sin(angle)];
}

export function RadarChart({ scores, size = 280 }: { scores: Scores; size?: number }) {
  const cx = size / 2;
  const cy = size / 2;
  const rMax = size / 2 - 44;

  const rings = [0.25, 0.5, 0.75, 1].map((f) =>
    AXES.map((_, i) => point(cx, cy, rMax * f, i).join(",")).join(" "),
  );
  const valuePoly = AXES.map((axis, i) =>
    point(cx, cy, rMax * Math.max(0, Math.min(1, scores[axis.key])), i).join(","),
  ).join(" ");

  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      role="img"
      aria-label={`Five-axis match radar: ${AXES.map((a) => `${a.label} ${Math.round(scores[a.key] * 100)}%`).join(", ")}`}
    >
      {rings.map((pts, i) => (
        <polygon key={i} points={pts} fill="none" stroke="var(--border)" strokeWidth="1" />
      ))}
      {AXES.map((_, i) => {
        const [x, y] = point(cx, cy, rMax, i);
        return <line key={i} x1={cx} y1={cy} x2={x} y2={y} stroke="var(--border)" strokeWidth="1" />;
      })}
      <polygon points={valuePoly} fill="var(--accent)" fillOpacity="0.16" stroke="var(--accent)" strokeWidth="2" strokeLinejoin="round" />
      {AXES.map((axis, i) => {
        const [x, y] = point(cx, cy, rMax * Math.max(0, Math.min(1, scores[axis.key])), i);
        return <circle key={axis.key} cx={x} cy={y} r="3.5" fill="var(--accent)" />;
      })}
      {AXES.map((axis, i) => {
        const [x, y] = point(cx, cy, rMax + 24, i);
        return (
          <text
            key={axis.key}
            x={x}
            y={y}
            textAnchor="middle"
            dominantBaseline="middle"
            fontSize="11"
            fontFamily="var(--sans)"
            fill="var(--ink-dim)"
          >
            {axis.label}
          </text>
        );
      })}
    </svg>
  );
}
