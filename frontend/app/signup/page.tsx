"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError, register, setSession } from "@/lib/api";

const STEPS = ["Account", "Basics", "Identity", "Audience", "Review"] as const;

interface FormData {
  email: string;
  password: string;
  confirm: string;
  name: string;
  industry: string;
  brand_identity: string;
  brand_values: string;
  target_audience: string;
  brand_voice: string;
}

const EMPTY: FormData = {
  email: "",
  password: "",
  confirm: "",
  name: "",
  industry: "",
  brand_identity: "",
  brand_values: "",
  target_audience: "",
  brand_voice: "",
};

const REVIEW_FIELDS: { key: keyof FormData; label: string; step: number }[] = [
  { key: "email", label: "Email", step: 0 },
  { key: "name", label: "Brand name", step: 1 },
  { key: "industry", label: "Industry", step: 1 },
  { key: "brand_identity", label: "Brand identity", step: 2 },
  { key: "brand_values", label: "Brand values", step: 2 },
  { key: "target_audience", label: "Target audience", step: 3 },
  { key: "brand_voice", label: "Brand voice", step: 3 },
];

export default function SignupPage() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [form, setForm] = useState<FormData>(EMPTY);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  function set<K extends keyof FormData>(key: K, value: string) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  function stepValid(): boolean {
    switch (step) {
      case 0:
        return form.email.includes("@") && form.password.length >= 8 && form.password === form.confirm;
      case 1:
        return form.name.trim() !== "" && form.industry.trim() !== "";
      case 2:
        return form.brand_identity.trim() !== "" && form.brand_values.trim() !== "";
      case 3:
        return form.target_audience.trim() !== "" && form.brand_voice.trim() !== "";
      default:
        return true;
    }
  }

  async function handleSubmit() {
    setError(null);
    setSubmitting(true);
    try {
      const token = await register(form.email, form.password, {
        name: form.name,
        brand_identity: form.brand_identity,
        brand_values: form.brand_values,
        target_audience: form.target_audience,
        industry: form.industry,
        brand_voice: form.brand_voice,
      });
      setSession(token.access_token, form.email);
      router.replace("/opportunities");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong — try again.");
      setSubmitting(false);
    }
  }

  return (
    <div className="wizard">
      <p className="wordmark" style={{ marginBottom: 20 }}>
        TrendSync AI<span className="dot">.</span>
      </p>
      <div className="wizard-card">
        <div className="wizard-steps">
          {STEPS.map((label, i) => (
            <div key={label} className={`wizard-step ${i < step ? "done" : ""} ${i === step ? "current" : ""}`}>
              <div className="bar" />
              <span>{label}</span>
            </div>
          ))}
        </div>

        {error && <div className="form-error">{error}</div>}

        {step === 0 && (
          <>
            <h2>Create your workspace</h2>
            <p className="step-sub">Your login for the TrendSync dashboard.</p>
            <div className="field">
              <label htmlFor="su-email">Email</label>
              <input id="su-email" type="email" autoComplete="email" value={form.email} onChange={(e) => set("email", e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="su-pass">Password</label>
              <input id="su-pass" type="password" autoComplete="new-password" value={form.password} onChange={(e) => set("password", e.target.value)} />
              <span className="hint">At least 8 characters.</span>
            </div>
            <div className="field">
              <label htmlFor="su-confirm">Confirm password</label>
              <input id="su-confirm" type="password" autoComplete="new-password" value={form.confirm} onChange={(e) => set("confirm", e.target.value)} />
              {form.confirm !== "" && form.confirm !== form.password && (
                <span className="hint" style={{ color: "var(--risk-high)" }}>Passwords don&apos;t match yet.</span>
              )}
            </div>
          </>
        )}

        {step === 1 && (
          <>
            <h2>Tell us about your brand</h2>
            <p className="step-sub">This becomes the baseline TrendSync matches every trend against.</p>
            <div className="field">
              <label htmlFor="su-name">Brand name</label>
              <input id="su-name" type="text" value={form.name} onChange={(e) => set("name", e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="su-industry">Industry</label>
              <input id="su-industry" type="text" placeholder="e.g. specialty coffee retail" value={form.industry} onChange={(e) => set("industry", e.target.value)} />
              <span className="hint">One of five signals we match against incoming trends.</span>
            </div>
          </>
        )}

        {step === 2 && (
          <>
            <h2>What do you stand for?</h2>
            <p className="step-sub">The more specific you are, the sharper your matches.</p>
            <div className="field">
              <label htmlFor="su-identity">Brand identity</label>
              <textarea id="su-identity" placeholder="Who is your brand, fundamentally?" value={form.brand_identity} onChange={(e) => set("brand_identity", e.target.value)} />
              <span className="hint">One of five signals we match against incoming trends.</span>
            </div>
            <div className="field">
              <label htmlFor="su-values">Brand values</label>
              <textarea id="su-values" placeholder="What ethical or social stance do you take?" value={form.brand_values} onChange={(e) => set("brand_values", e.target.value)} />
              <span className="hint">One of five signals we match against incoming trends.</span>
            </div>
          </>
        )}

        {step === 3 && (
          <>
            <h2>Audience &amp; voice</h2>
            <p className="step-sub">Who you talk to, and how you sound when you do.</p>
            <div className="field">
              <label htmlFor="su-audience">Target audience</label>
              <textarea id="su-audience" placeholder="Who do you sell to?" value={form.target_audience} onChange={(e) => set("target_audience", e.target.value)} />
              <span className="hint">One of five signals we match against incoming trends.</span>
            </div>
            <div className="field">
              <label htmlFor="su-voice">Brand voice</label>
              <textarea id="su-voice" placeholder="Your tone — urgent, playful, serious…" value={form.brand_voice} onChange={(e) => set("brand_voice", e.target.value)} />
              <span className="hint">One of five signals we match against incoming trends.</span>
            </div>
          </>
        )}

        {step === 4 && (
          <>
            <h2>Ready to launch</h2>
            <p className="step-sub">Double-check everything — you can still edit any answer.</p>
            <div className="review-list">
              {REVIEW_FIELDS.map(({ key, label, step: target }) => (
                <div key={key} className="review-row">
                  <div className="k">
                    {label}
                    <button type="button" onClick={() => setStep(target)}>Edit</button>
                  </div>
                  <div className="v">{form[key]}</div>
                </div>
              ))}
            </div>
          </>
        )}

        <div className="wizard-nav">
          {step > 0 ? (
            <button type="button" className="btn btn-secondary" onClick={() => setStep((s) => s - 1)} disabled={submitting}>
              Back
            </button>
          ) : (
            <span />
          )}
          {step < 4 ? (
            <button type="button" className="btn btn-primary" onClick={() => setStep((s) => s + 1)} disabled={!stepValid()}>
              Continue
            </button>
          ) : (
            <button type="button" className="btn btn-primary" onClick={handleSubmit} disabled={submitting}>
              {submitting ? (
                <>
                  <span className="spinner" /> Setting up your workspace…
                </>
              ) : (
                "Create workspace"
              )}
            </button>
          )}
        </div>
        {step === 4 && !submitting && (
          <p style={{ fontSize: "0.8rem", color: "var(--ink-faint)", marginTop: 14, marginBottom: 0 }}>
            We&apos;ll also check your brand against trends from the last 7 days — your feed may already have matches waiting.
          </p>
        )}
      </div>
      <p className="auth-foot">
        Already have an account? <Link href="/login">Log in</Link>
      </p>
    </div>
  );
}
