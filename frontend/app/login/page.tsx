"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError, login, setSession } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const token = await login(email, password);
      setSession(token.access_token, email);
      router.replace("/opportunities");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong — try again.");
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-split">
      <div className="auth-hero">
        <span className="wordmark">
          TrendSync AI<span className="dot">.</span>
        </span>
        <h1>
          See the trends that matter to your brand — <em>before your competitors do.</em>
        </h1>
        <p className="hero-sub">
          AI-matched marketing opportunities from live news, scored against your brand&apos;s
          identity, values, audience, industry, and voice.
        </p>
      </div>
      <div className="auth-panel">
        <div className="auth-card">
          <h2>Welcome back</h2>
          <p className="sub">Log in to your workspace.</p>
          {error && <div className="form-error">{error}</div>}
          <form onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="email">Email</label>
              <input
                id="email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              <span className="hint">
                <button
                  type="button"
                  className="btn-ghost"
                  style={{ padding: 0, fontSize: "0.8rem" }}
                  onClick={() => setShowPassword((v) => !v)}
                >
                  {showPassword ? "Hide password" : "Show password"}
                </button>
              </span>
            </div>
            <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
              {submitting ? <span className="spinner" aria-label="Logging in" /> : "Log in"}
            </button>
          </form>
          <p className="auth-foot">
            Don&apos;t have an account? <Link href="/signup">Create one</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
