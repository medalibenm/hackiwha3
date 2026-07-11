"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearSession, getEmail, getMyBrand, getToken } from "@/lib/api";
import type { BrandOut } from "@/lib/types";

const NAV = [
  { href: "/opportunities", label: "Opportunities", icon: "◎" },
  { href: "/brand", label: "Brand Profile", icon: "▣" },
  { href: "/insights", label: "Insights", icon: "▤" },
];

const TITLES: Record<string, string> = {
  "/opportunities": "Opportunities",
  "/brand": "Brand Profile",
  "/insights": "Insights",
};

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [ready, setReady] = useState(false);
  const [brand, setBrand] = useState<BrandOut | null>(null);
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setEmail(getEmail());
    setReady(true);
    getMyBrand().then(setBrand).catch(() => {});
  }, [router]);

  if (!ready) return <div className="center-screen">Loading…</div>;

  const title =
    Object.entries(TITLES).find(([prefix]) => pathname.startsWith(prefix))?.[1] ?? "TrendSync";

  function logout() {
    clearSession();
    router.replace("/login");
  }

  return (
    <div className="shell">
      <aside className="rail">
        <span className="wordmark">
          TrendSync AI<span className="dot">.</span>
        </span>
        <nav>
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={pathname.startsWith(item.href) ? "active" : ""}
            >
              <span aria-hidden="true">{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="rail-foot">
          <div className="brand-line">
            <span
              className={`status-dot ${brand?.status === "PAUSED" ? "paused" : brand?.status === "CHURNED" ? "churned" : ""}`}
            />
            {brand?.name ?? "…"}
          </div>
          <div className="email">{email}</div>
          <button type="button" onClick={logout}>
            Log out
          </button>
        </div>
      </aside>
      <div className="main">
        <header className="topbar">
          <h1>{title}</h1>
        </header>
        <main className="page">{children}</main>
      </div>
    </div>
  );
}
