import { clsx } from "clsx";
import { Loader2, type LucideIcon } from "lucide-react";
import type { Product } from "../types";

export function StatCard({
  icon: Icon,
  label,
  value,
  accent = "text-ember",
  hint
}: {
  icon: LucideIcon;
  label: string;
  value: string | number;
  accent?: string;
  hint?: string;
}) {
  return (
    <div className="card p-5 animate-fade-in">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-current/60">{label}</p>
        <Icon className={clsx("h-5 w-5", accent)} />
      </div>
      <p className="mt-3 text-3xl font-bold tracking-tight">{value}</p>
      {hint && <p className="mt-1 text-xs text-current/50">{hint}</p>}
    </div>
  );
}

export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={clsx("h-4 w-4 animate-spin", className)} />;
}

export function EmptyState({
  icon: Icon,
  title,
  subtitle
}: {
  icon: LucideIcon;
  title: string;
  subtitle?: string;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-black/10 dark:border-white/15 py-12 text-center">
      <Icon className="h-8 w-8 text-current/30" />
      <p className="mt-3 font-medium text-current/70">{title}</p>
      {subtitle && <p className="mt-1 text-sm text-current/50">{subtitle}</p>}
    </div>
  );
}

function stockTone(quantity: number): string {
  if (quantity <= 2) return "bg-red-500/15 text-red-600 dark:text-red-400";
  if (quantity <= 5) return "bg-amber-500/15 text-amber-600 dark:text-amber-400";
  return "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400";
}

export function ProductCard({ product }: { product: Product }) {
  return (
    <div className="card group p-4 transition hover:-translate-y-0.5 hover:shadow-glow animate-fade-in">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="truncate font-semibold leading-tight" title={product.name}>
            {product.name}
          </h3>
          <p className="mt-0.5 text-sm text-current/60">{product.brand || "—"}</p>
        </div>
        <span
          className={clsx(
            "shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold",
            stockTone(product.quantity)
          )}
        >
          {product.quantity} in stock
        </span>
      </div>
      {product.description && (
        <p className="mt-2 line-clamp-2 text-sm text-current/70">{product.description}</p>
      )}
      <div className="mt-3 flex items-center justify-between">
        {product.category ? <span className="chip">{product.category}</span> : <span />}
        <span className="font-semibold">
          {product.price != null ? `$${product.price.toFixed(2)}` : ""}
        </span>
      </div>
    </div>
  );
}
