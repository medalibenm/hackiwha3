"use client";

import { useEffect, useMemo, useState } from "react";
import { ApiError, getMyBrand, updateMyBrand } from "@/lib/api";
import type { BrandCreate, BrandOut } from "@/lib/types";

const AXES: { key: keyof BrandCreate; label: string }[] = [
  { key: "brand_identity", label: "Brand identity" },
  { key: "brand_values", label: "Brand values" },
  { key: "target_audience", label: "Target audience" },
  { key: "industry", label: "Industry" },
  { key: "brand_voice", label: "Brand voice" },
];

const STATUS_PILL: Record<string, string> = {
  ACTIVE: "pill-green",
  PAUSED: "pill-amber",
  CHURNED: "pill-red",
};

export default function BrandProfilePage() {
  const [brand, setBrand] = useState<BrandOut | null>(null);
  const [draft, setDraft] = useState<Partial<BrandCreate>>({});
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    getMyBrand()
      .then(setBrand)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load your brand profile."),
      );
  }, []);

  const changes = useMemo(() => {
    if (!brand) return {};
    const diff: Partial<BrandCreate> = {};
    (Object.keys(draft) as (keyof BrandCreate)[]).forEach((key) => {
      const value = draft[key];
      if (value !== undefined && value !== brand[key]) diff[key] = value;
    });
    return diff;
  }, [draft, brand]);

  const dirty = Object.keys(changes).length > 0;

  function value(key: keyof BrandCreate): string {
    return draft[key] ?? brand?.[key] ?? "";
  }

  async function handleSave() {
    setSaving(true);
    setError(null);
    try {
      const changedAxes = AXES.filter((a) => a.key in changes).map((a) => a.key);
      const updated = await updateMyBrand(changes);
      setBrand(updated);
      setDraft({});
      setToast(
        changedAxes.length > 0
          ? `Brand profile updated · re-embedding ${changedAxes.join(", ")}`
          : "Brand profile updated",
      );
      setTimeout(() => setToast(null), 3500);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't save changes — try again.");
    } finally {
      setSaving(false);
    }
  }

  if (error && !brand) return <div className="form-error">{error}</div>;
  if (!brand) {
    return (
      <div className="center-screen">
        <span className="spinner dark" aria-label="Loading" />
      </div>
    );
  }

  return (
    <div className="profile">
      {error && <div className="form-error">{error}</div>}
      <div className="profile-head">
        <input
          aria-label="Brand name"
          value={value("name")}
          onChange={(e) => setDraft((d) => ({ ...d, name: e.target.value }))}
        />
        <span className={`pill ${STATUS_PILL[brand.status] ?? "pill-neutral"}`}>
          {brand.status.toLowerCase()}
        </span>
      </div>

      <div className="axis-cards">
        {AXES.map((axis) => (
          <div key={axis.key} className="card axis-card">
            <span className="k">{axis.label}</span>
            <textarea
              aria-label={axis.label}
              value={value(axis.key)}
              onChange={(e) => setDraft((d) => ({ ...d, [axis.key]: e.target.value }))}
            />
            <p className="caption">Changing this re-runs matching using the new value.</p>
          </div>
        ))}
      </div>

      {dirty && (
        <div className="save-bar">
          <button className="btn btn-ghost" onClick={() => setDraft({})} disabled={saving}>
            Discard changes
          </button>
          <button className="btn btn-primary" onClick={handleSave} disabled={saving}>
            {saving ? (
              <>
                <span className="spinner" /> Saving…
              </>
            ) : (
              "Save changes"
            )}
          </button>
        </div>
      )}

      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  );
}
