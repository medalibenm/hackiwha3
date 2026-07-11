import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TrendSync AI",
  description: "See the trends that matter to your brand — before your competitors do.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
