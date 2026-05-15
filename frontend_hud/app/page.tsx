"use client";

import { motion } from "framer-motion";
import { useEffect, useMemo, useState } from "react";

import { AgentFlow } from "@/components/AgentFlow";
import { ConfidenceMeter } from "@/components/ConfidenceMeter";
import { HudScene } from "@/components/HudScene";
import { ThinkingPanel } from "@/components/ThinkingPanel";
import { HudSocketClient } from "@/lib/socket";

type ThinkingEvent = {
  ts: string;
  stage: string;
  detail: string;
};

export default function Page() {
  const [events, setEvents] = useState<ThinkingEvent[]>([]);
  const [confidence, setConfidence] = useState(0.78);

  const socket = useMemo(() => new HudSocketClient(), []);

  useEffect(() => {
    socket.connect("ws://localhost:8770/stream", (event) => {
      if (event.type === "thinking") {
        const stage = String(event.stage ?? "update");
        const detail = String(event.detail ?? "");
        const ts = new Date().toISOString();
        setEvents((prev) => [{ stage, detail, ts }, ...prev].slice(0, 80));
      }
    });

    const interval = window.setInterval(() => {
      setConfidence((prev) => {
        const delta = (Math.random() - 0.5) * 0.08;
        return Math.max(0.45, Math.min(0.98, prev + delta));
      });
    }, 2400);

    return () => window.clearInterval(interval);
  }, [socket]);

  return (
    <main className="hud-grid min-h-screen p-4 text-text md:p-6">
      <div className="mx-auto max-w-[1400px]">
        <motion.header
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mb-4 panel flex items-center justify-between px-4 py-3"
        >
          <div>
            <h1 className="font-display text-2xl tracking-[0.24em] text-glowcyan">JARVIS AI OS</h1>
            <p className="font-body text-sm text-muted">Multi-agent orchestration, hybrid retrieval, realtime cognition</p>
          </div>
          <div className="font-display text-right text-xs tracking-widest text-signalamber">
            <div>SYSTEM MODE: CINEMATIC</div>
            <div>STATUS: ONLINE</div>
          </div>
        </motion.header>

        <section className="grid gap-4 lg:grid-cols-3">
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }} className="space-y-4 lg:col-span-2">
            <HudScene />
            <AgentFlow />
          </motion.div>
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.2 }} className="space-y-4">
            <ConfidenceMeter value={confidence} />
            <ThinkingPanel events={events} />
          </motion.div>
        </section>
      </div>
    </main>
  );
}
