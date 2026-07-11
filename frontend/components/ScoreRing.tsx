export function ScoreRing({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const r = 22;
  const c = 2 * Math.PI * r;
  return (
    <div className="score-ring" title={`Composite score ${pct}%`}>
      <svg width="52" height="52" viewBox="0 0 52 52" role="img" aria-label={`Composite score ${pct}%`}>
        <circle cx="26" cy="26" r={r} fill="none" stroke="var(--surface-2)" strokeWidth="5" />
        <circle
          cx="26"
          cy="26"
          r={r}
          fill="none"
          stroke="var(--accent)"
          strokeWidth="5"
          strokeLinecap="round"
          strokeDasharray={`${(pct / 100) * c} ${c}`}
        />
      </svg>
      <span className="num">{pct}%</span>
    </div>
  );
}
