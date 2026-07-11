"use client";

import { useEffect, useState } from "react";
import { ApiError, getCostReport, getStats } from "@/lib/api";
import type { CostReport, Stats } from "@/lib/types";

const WINDOWS = [7, 30, 90];

const PROVIDER_LABELS: Record<string, string> = {
  CURRENTSAPI: "CurrentsAPI",
  GROQ: "Groq",
  MISTRAL: "Mistral",
};

export default function InsightsPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [report, setReport] = useState<CostReport | null>(null);
  const [windowDays, setWindowDays] = useState(30);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getStats()
      .then(setStats)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load stats."));
  }, []);

  useEffect(() => {
    setReport(null);
    getCostReport(windowDays)
      .then(setReport)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load cost report."),
      );
  }, [windowDays]);

  const providers = report ? Object.entries(report.by_provider) : [];
  const maxCost = Math.max(0.0001, ...providers.map(([, v]) => v.cost_estimate));
  const fallback = report?.fallback_rate_percent ?? 0;

  return (
    <div>
      {error && <div className="form-error">{error}</div>}

      <div className="stat-tiles">
        <div className="card stat-tile">
          <span className="k">Total events</span>
          <div className="v">{stats ? stats.total_events : "—"}</div>
        </div>
        <div className="card stat-tile">
          <span className="k">Total opportunities</span>
          <div className="v">{stats ? stats.total_opportunities : "—"}</div>
        </div>
        <div className="card stat-tile">
          <span className="k">Active brands</span>
          <div className="v">{stats ? stats.active_brands : "—"}</div>
        </div>
      </div>

      <div className="segmented" role="tablist" aria-label="Report window">
        {WINDOWS.map((w) => (
          <button
            key={w}
            role="tab"
            aria-selected={windowDays === w}
            className={windowDays === w ? "active" : ""}
            onClick={() => setWindowDays(w)}
          >
            {w} days
          </button>
        ))}
      </div>

      <div className="insights-grid">
        <div className="card">
          <h3 className="card-title">Cost by provider</h3>
          {report === null ? (
            <p className="pending-note">Loading…</p>
          ) : providers.length === 0 ? (
            <p className="pending-note">No API usage recorded in this window yet.</p>
          ) : (
            providers.map(([provider, v]) => (
              <div key={provider} className="bar-row">
                <span className="label">{PROVIDER_LABELS[provider] ?? provider.toLowerCase()}</span>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{ width: `${(v.cost_estimate / maxCost) * 100}%` }}
                  />
                </div>
                <span className="amount">${v.cost_estimate.toFixed(4)}</span>
              </div>
            ))
          )}
          {report !== null && providers.length > 0 && (
            <p style={{ fontSize: "0.78rem", color: "var(--ink-faint)", marginBottom: 0 }}>
              {providers.map(([p, v]) => `${PROVIDER_LABELS[p] ?? p}: ${v.calls} calls`).join(" · ")}
            </p>
          )}
        </div>

        <div className="card">
          <h3 className="card-title">Fallback rate</h3>
          <p className="fallback-big">{report === null ? "—" : `${fallback.toFixed(1)}%`}</p>
          <p className="fallback-caption">
            Share of reasoning calls that fell back from Groq to Mistral in this window.
          </p>
          <div className="fallback-track">
            <div
              className={`fallback-fill ${fallback > 20 ? "hot" : ""}`}
              style={{ width: `${Math.min(100, fallback)}%` }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
