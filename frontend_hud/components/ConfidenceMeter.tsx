"use client";

type Props = {
  value: number;
};

export function ConfidenceMeter({ value }: Props) {
  const normalized = Math.max(0, Math.min(1, value));
  const percent = Math.round(normalized * 100);
  const color = percent >= 75 ? "bg-accentmint" : percent >= 45 ? "bg-signalamber" : "bg-red-400";

  return (
    <div className="panel p-4">
      <div className="mb-2 font-display text-sm tracking-wide text-muted">CONFIDENCE</div>
      <div className="h-3 w-full overflow-hidden rounded-full bg-slatepanel">
        <div className={`h-full ${color} transition-all duration-700`} style={{ width: `${percent}%` }} />
      </div>
      <div className="mt-2 font-body text-lg">{percent}%</div>
    </div>
  );
}
