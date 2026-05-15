import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "JARVIS HUD",
  description: "Cinematic multi-agent AI command interface"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
