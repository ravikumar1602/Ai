"use client";

type ThinkingEvent = {
  ts: string;
  stage: string;
  detail: string;
};

type Props = {
  events: ThinkingEvent[];
};

export function ThinkingPanel({ events }: Props) {
  return (
    <div className="panel h-72 overflow-y-auto p-4">
      <div className="mb-3 font-display text-sm tracking-widest text-glowcyan">LIVE THINKING STREAM</div>
      <div className="space-y-2">
        {events.length === 0 ? <Row stage="idle" detail="Awaiting events..." ts="" /> : null}
        {events.map((event, idx) => (
          <Row key={`${event.ts}-${idx}`} stage={event.stage} detail={event.detail} ts={event.ts} />
        ))}
      </div>
    </div>
  );
}

function Row({ stage, detail, ts }: ThinkingEvent) {
  return (
    <div className="rounded-md border border-[rgba(76,231,255,0.25)] bg-[rgba(8,22,35,0.58)] p-2">
      <div className="font-display text-xs text-accentmint">{stage.toUpperCase()}</div>
      <div className="font-body text-sm text-text">{detail}</div>
      {ts ? <div className="text-xs text-muted">{new Date(ts).toLocaleTimeString()}</div> : null}
    </div>
  );
}
