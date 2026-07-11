"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ApiError, listOpportunities } from "@/lib/api";
import { timeAgo } from "@/lib/time";
import type { OpportunityListOut, OpportunityOut, OpportunityStatus } from "@/lib/types";
import { ScoreRing } from "@/components/ScoreRing";
import { StatusPill } from "@/components/StatusPill";

const FILTERS: { label: string; value: OpportunityStatus | null }[] = [
  { label: "All", value: null },
  { label: "Pending", value: "PENDING" },
  { label: "Viewed", value: "VIEWED" },
  { label: "Dismissed", value: "DISMISSED" },
  { label: "Acted on", value: "ACTED_ON" },
];

const PAGE_SIZE = 20;

function reasoningExcerpt(opp: OpportunityOut): string {
  const parts = Object.values(opp.match_reasoning ?? {});
  return parts.length > 0 ? parts[0] : "";
}

export default function OpportunitiesPage() {
  const [filter, setFilter] = useState<OpportunityStatus | null>(null);
  const [page, setPage] = useState(0);
  const [data, setData] = useState<OpportunityListOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (status: OpportunityStatus | null, pageIndex: number) => {
    setLoading(true);
    setError(null);
    try {
      const result = await listOpportunities({
        status: status ?? undefined,
        skip: pageIndex * PAGE_SIZE,
        limit: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load opportunities.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load(filter, page);
  }, [filter, page, load]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <div>
      <div className="filter-row" role="tablist" aria-label="Filter by status">
        {FILTERS.map((f) => (
          <button
            key={f.label}
            className={`filter-pill ${filter === f.value ? "active" : ""}`}
            onClick={() => {
              setFilter(f.value);
              setPage(0);
            }}
          >
            {f.label}
          </button>
        ))}
      </div>

      {error && <div className="form-error">{error}</div>}

      {loading ? (
        <div>
          <div className="scanning" role="status" aria-live="polite">
            <span className="radar-sweep" aria-hidden="true" />
            <span>
              Scanning for matches<span className="dots" />
            </span>
          </div>
          <div className="opp-list" aria-hidden="true">
            {[0, 1, 2, 3].map((i) => (
              <div key={i} className="skel-card">
                <div className="skel-pill" />
                <div className="skel-line skel-title" style={{ width: `${60 - i * 7}%` }} />
                <div className="skel-line skel-excerpt" style={{ width: `${85 - i * 5}%` }} />
                <div className="skel-bottom">
                  <div className="skel-ring" />
                  <div className="skel-stat" />
                  <div className="skel-stat" />
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : data && data.items.length === 0 ? (
        <div className="empty-state">
          <svg width="72" height="72" viewBox="0 0 72 72" aria-hidden="true" style={{ opacity: 0.5 }}>
            <circle cx="36" cy="36" r="30" fill="none" stroke="var(--accent)" strokeWidth="1.5" />
            <circle cx="36" cy="36" r="19" fill="none" stroke="var(--border)" strokeWidth="1.5" />
            <circle cx="36" cy="36" r="8" fill="none" stroke="var(--border)" strokeWidth="1.5" />
            <circle cx="48" cy="26" r="3.5" fill="var(--accent)" />
          </svg>
          <h3>No opportunities yet</h3>
          <p>
            Matches appear automatically as new trends are detected, roughly every 3 hours.
            {filter !== null && " Try clearing the status filter."}
          </p>
        </div>
      ) : data ? (
        <>
          <div className="opp-list">
            {data.items.map((opp, i) => (
              <Link
                key={opp.id}
                href={`/opportunities/${opp.id}`}
                className={`opp-card enter ${opp.status === "DISMISSED" ? "dismissed" : ""}`}
                style={{ "--enter-delay": `${Math.min(i, 8) * 60}ms` } as React.CSSProperties}
              >
                <div className="opp-card-top">
                  <div style={{ minWidth: 0 }}>
                    <h3>{opp.event?.title ?? `Opportunity ${opp.id.slice(0, 8)}`}</h3>
                    <p className="excerpt">{reasoningExcerpt(opp)}</p>
                  </div>
                  <StatusPill status={opp.status} />
                </div>
                <div className="opp-card-stats">
                  <ScoreRing score={opp.composite_score} />
                  <div className="ministat">
                    <span className="k">Relevance</span>
                    <span className="v">{opp.relevance_score.toFixed(2)}</span>
                  </div>
                  <div className="ministat">
                    <span className="k">Confidence</span>
                    <span className="v">{opp.confidence_score.toFixed(2)}</span>
                  </div>
                  <span className="opp-card-time">{timeAgo(opp.created_at)}</span>
                </div>
              </Link>
            ))}
          </div>
          <div className="pagination">
            <span>
              Showing {data.total === 0 ? 0 : data.skip + 1}–{Math.min(data.skip + PAGE_SIZE, data.total)} of {data.total}
            </span>
            <div className="btns">
              <button className="btn btn-secondary" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>
                Previous
              </button>
              <button
                className="btn btn-secondary"
                disabled={page >= totalPages - 1}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </button>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
