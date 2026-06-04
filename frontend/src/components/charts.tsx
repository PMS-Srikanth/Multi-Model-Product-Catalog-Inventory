import { clsx } from "clsx";

export interface Slice {
  label: string;
  value: number;
}

const PALETTE = [
  "#f25f4c",
  "#6366f1",
  "#10b981",
  "#f59e0b",
  "#06b6d4",
  "#ec4899",
  "#8b5cf6",
  "#84cc16",
  "#ef4444",
  "#14b8a6"
];

export function color(index: number): string {
  return PALETTE[index % PALETTE.length];
}

export function BarChart({ data }: { data: Slice[] }) {
  const max = Math.max(1, ...data.map((d) => d.value));
  if (data.length === 0) {
    return <p className="text-sm text-current/50">No data yet.</p>;
  }
  return (
    <div className="space-y-3">
      {data.map((d, i) => (
        <div key={d.label} className="flex items-center gap-3">
          <span className="w-28 shrink-0 truncate text-sm text-current/70" title={d.label}>
            {d.label}
          </span>
          <div className="relative h-6 flex-1 overflow-hidden rounded-lg bg-black/5 dark:bg-white/10">
            <div
              className="flex h-full items-center justify-end rounded-lg px-2 text-xs font-semibold text-white transition-all duration-500"
              style={{ width: `${(d.value / max) * 100}%`, background: color(i) }}
            >
              {d.value > 0 && (d.value / max) * 100 > 14 ? d.value : ""}
            </div>
            {(d.value / max) * 100 <= 14 && (
              <span className="absolute right-2 top-1/2 -translate-y-1/2 text-xs font-semibold text-current/70">
                {d.value}
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

export function Donut({ data, size = 168 }: { data: Slice[]; size?: number }) {
  const total = data.reduce((sum, d) => sum + d.value, 0);
  const stroke = 22;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;

  return (
    <div className="flex items-center gap-6">
      <svg width={size} height={size} className="-rotate-90">
        {total === 0 && (
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            strokeWidth={stroke}
            className="stroke-black/10 dark:stroke-white/10"
          />
        )}
        {data.map((d, i) => {
          const fraction = total > 0 ? d.value / total : 0;
          const dash = fraction * circumference;
          const seg = (
            <circle
              key={d.label}
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke={color(i)}
              strokeWidth={stroke}
              strokeDasharray={`${dash} ${circumference - dash}`}
              strokeDashoffset={-offset}
              strokeLinecap="butt"
            />
          );
          offset += dash;
          return seg;
        })}
      </svg>
      <div className="space-y-1.5">
        {data.map((d, i) => (
          <div key={d.label} className="flex items-center gap-2 text-sm">
            <span
              className="h-2.5 w-2.5 rounded-full"
              style={{ background: color(i) }}
            />
            <span className="text-current/70">{d.label}</span>
            <span className="font-semibold">{d.value}</span>
          </div>
        ))}
        {data.length === 0 && <p className="text-sm text-current/50">No data yet.</p>}
      </div>
    </div>
  );
}

export function Sparkline({ values, className }: { values: number[]; className?: string }) {
  const max = Math.max(1, ...values);
  const min = Math.min(0, ...values);
  const range = max - min || 1;
  const pts = values
    .map((v, i) => {
      const x = (i / Math.max(1, values.length - 1)) * 100;
      const y = 100 - ((v - min) / range) * 100;
      return `${x},${y}`;
    })
    .join(" ");
  return (
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" className={clsx("h-10 w-full", className)}>
      <polyline points={pts} fill="none" stroke="currentColor" strokeWidth="3" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}
