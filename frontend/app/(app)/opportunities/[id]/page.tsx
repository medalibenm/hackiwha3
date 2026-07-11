"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  ApiError,
  getOpportunity,
  markSeen,
  submitFeedback,
  updateOpportunityStatus,
} from "@/lib/api";
import { timeAgo } from "@/lib/time";
import type { OpportunityDetailOut, OpportunityStatus } from "@/lib/types";
import { RadarChart } from "@/components/RadarChart";
import { RiskPill, StatusPill } from "@/components/StatusPill";

const AXIS_ROWS = [
  { simKey: "similarity_theme", reasonKey: "theme", label: "Theme" },
  { simKey: "similarity_ethical", reasonKey: "ethical_alignment", label: "Ethical alignment" },
  { simKey: "similarity_audience", reasonKey: "target_audience", label: "Audience" },
  { simKey: "similarity_industry", reasonKey: "industry", label: "Industry" },
  { simKey: "similarity_voice", reasonKey: "brand_voice", label: "Voice" },
] as const;

const CREATIVE_TABS = [
  { key: "concepts", label: "Concepts" },
  { key: "content_ideas", label: "Content ideas" },
  { key: "ad_angles", label: "Ad angles" },
] as const;

export default function OpportunityDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [opp, setOpp] = useState<OpportunityDetailOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<"up" | "down" | null>(null);
  const [tab, setTab] = useState<(typeof CREATIVE_TABS)[number]["key"]>("concepts");
  const [acting, setActing] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const detail = await getOpportunity(id);
        if (cancelled) return;
        setOpp(detail);
        markSeen(id).catch(() => {});
        if (detail.status === "PENDING") {
          updateOpportunityStatus(id, "VIEWED")
            .then((updated) => {
              if (!cancelled) setOpp(updated);
            })
            .catch(() => {});
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Failed to load this opportunity.");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [id]);

  function flash(message: string) {
    setToast(message);
    setTimeout(() => setToast(null), 2500);
  }

  async function handleFeedback(value: "up" | "down") {
    setFeedback(value);
    try {
      await submitFeedback(id, value);
      flash(value === "up" ? "Thanks — noted as a good match." : "Thanks — we'll tune future matches.");
    } catch {
      setFeedback(null);
      flash("Couldn't record feedback — try again.");
    }
  }

  async function handleStatus(status: OpportunityStatus) {
    setActing(true);
    try {
      const updated = await updateOpportunityStatus(id, status);
      setOpp(updated);
      flash(status === "DISMISSED" ? "Opportunity dismissed." : "Marked as acted on.");
    } catch {
      flash("Couldn't update status — try again.");
    } finally {
      setActing(false);
    }
  }

  if (error) {
    return (
      <div>
        <Link href="/opportunities" className="back-link">← Back to opportunities</Link>
        <div className="form-error">{error}</div>
      </div>
    );
  }
  if (!opp) {
    return (
      <div>
        <Link href="/opportunities" className="back-link">← Back to opportunities</Link>
        <div className="scanning" role="status" aria-live="polite">
          <span className="radar-sweep" aria-hidden="true" />
          <span>
            Loading opportunity<span className="dots" />
          </span>
        </div>
        <div aria-hidden="true">
          <div className="skel-card" style={{ marginBottom: 20, border: "none", background: "transparent", padding: "0 0 6px" }}>
            <div className="skel-line skel-title" style={{ width: "55%", height: 26 }} />
            <div className="skel-line skel-excerpt" style={{ width: "80%" }} />
          </div>
          <div className="detail-grid">
            <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
              <div className="skel-card" style={{ height: 380 }}>
                <div className="skel-line skel-title" style={{ width: "35%" }} />
                <div className="skel-ring" style={{ width: 200, height: 200, margin: "30px auto" }} />
              </div>
              <div className="skel-card">
                <div className="skel-line skel-title" style={{ width: "40%" }} />
                <div className="skel-line skel-excerpt" style={{ width: "90%" }} />
                <div className="skel-line skel-excerpt" style={{ width: "70%" }} />
              </div>
            </div>
            <div className="skel-card" style={{ height: 280 }}>
              <div className="skel-line skel-title" style={{ width: "50%" }} />
              <div className="skel-line skel-excerpt" style={{ width: "85%" }} />
              <div className="skel-line skel-excerpt" style={{ width: "75%" }} />
              <div className="skel-line skel-excerpt" style={{ width: "80%" }} />
            </div>
          </div>
        </div>
      </div>
    );
  }

  const risk = opp.risk_assessment;
  const campaign = opp.campaign_recommendation;
  const activeIdeas = campaign?.[tab] ?? null;

  return (
    <div>
      <div className="detail-head">
        <Link href="/opportunities" className="back-link">← Back to opportunities</Link>
        <div className="detail-head-row">
          <div>
            <h2>{opp.event?.title ?? `Opportunity ${opp.id.slice(0, 8)}`}</h2>
            <div className="detail-meta">
              <StatusPill status={opp.status} />
              <span>Detected {timeAgo(opp.created_at)}</span>
              {opp.event?.trend_stage && <span className="pill pill-neutral">{opp.event.trend_stage.toLowerCase()}</span>}
              {opp.event?.sentiment && <span className="pill pill-neutral">{opp.event.sentiment.toLowerCase()}</span>}
            </div>
          </div>
          <div className="detail-actions">
            <button
              className={`thumb-btn ${feedback === "up" ? "active-up" : ""}`}
              onClick={() => handleFeedback("up")}
              aria-label="Good match"
              title="Good match"
            >
              👍
            </button>
            <button
              className={`thumb-btn ${feedback === "down" ? "active-down" : ""}`}
              onClick={() => handleFeedback("down")}
              aria-label="Poor match"
              title="Poor match"
            >
              👎
            </button>
            {opp.status !== "DISMISSED" && (
              <button className="btn btn-secondary" disabled={acting} onClick={() => handleStatus("DISMISSED")}>
                Dismiss
              </button>
            )}
            {opp.status !== "ACTED_ON" && (
              <button className="btn btn-primary" disabled={acting} onClick={() => handleStatus("ACTED_ON")}>
                Mark as acted on
              </button>
            )}
          </div>
        </div>
      </div>

      {opp.event && <p style={{ maxWidth: "68ch", color: "var(--ink-dim)", marginTop: 0, marginBottom: 26 }}>{opp.event.summary}</p>}

      <div className="detail-grid">
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          <div className="card">
            <h3 className="card-title">Match breakdown</h3>
            <div className="match-summary">
              <span className="big">{Math.round(opp.composite_score * 100)}%</span>
              <span className="sub">
                Relevance {opp.relevance_score.toFixed(2)} · Confidence {opp.confidence_score.toFixed(2)}
              </span>
            </div>
            <div className="radar-wrap">
              <RadarChart
                scores={{
                  similarity_theme: opp.similarity_theme,
                  similarity_ethical: opp.similarity_ethical,
                  similarity_audience: opp.similarity_audience,
                  similarity_industry: opp.similarity_industry,
                  similarity_voice: opp.similarity_voice,
                }}
              />
            </div>
            <div className="axis-rows">
              {AXIS_ROWS.map((axis) => (
                <div key={axis.simKey} className="axis-row">
                  <div className="axis-row-top">
                    <span className="name">{axis.label}</span>
                    <span className="val">{opp[axis.simKey].toFixed(2)}</span>
                  </div>
                  {opp.match_reasoning?.[axis.reasonKey] && (
                    <p className="why">{opp.match_reasoning[axis.reasonKey]}</p>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className={`card risk-card ${risk ? risk.risk_level.toLowerCase() : ""}`}>
            <h3 className="card-title">Risk assessment</h3>
            {risk ? (
              <>
                <RiskPill level={risk.risk_level} />
                {risk.risk_factors && risk.risk_factors.length > 0 && (
                  <div className="risk-factors">
                    {risk.risk_factors.map((factor) => (
                      <span key={factor} className="pill pill-neutral">{factor}</span>
                    ))}
                  </div>
                )}
                <p className="risk-rec">{risk.recommendation}</p>
              </>
            ) : (
              <p className="pending-note">Risk assessment is still being generated — check back shortly.</p>
            )}
          </div>
        </div>

        <div className="detail-side">
          <div className="card">
            <h3 className="card-title">Creative angles</h3>
            {campaign ? (
              <>
                <div className="tabs" role="tablist">
                  {CREATIVE_TABS.map((t) => (
                    <button
                      key={t.key}
                      role="tab"
                      aria-selected={tab === t.key}
                      className={`tab ${tab === t.key ? "active" : ""}`}
                      onClick={() => setTab(t.key)}
                    >
                      {t.label}
                    </button>
                  ))}
                </div>
                {activeIdeas && activeIdeas.length > 0 ? (
                  <ul className="idea-list">
                    {activeIdeas.map((idea, i) => (
                      <li key={i}>{idea}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="pending-note">Nothing generated for this section.</p>
                )}
                {campaign.cta && (
                  <div className="cta-box">
                    <span className="k">Suggested CTA</span>
                    <span className="v">{campaign.cta}</span>
                  </div>
                )}
              </>
            ) : (
              <p className="pending-note">Campaign ideas are still being generated — check back shortly.</p>
            )}
          </div>
        </div>
      </div>

      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  );
}
