import { useState } from "react";
import { Search, SearchX } from "lucide-react";
import { api } from "../api";
import type { Product } from "../types";
import { EmptyState, ProductCard, Spinner } from "./ui";

const SUGGESTIONS = ["wireless mouse for gaming", "ergonomic chair", "usb-c hub", "4k monitor"];

export function SearchView() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Product[] | null>(null);
  const [busy, setBusy] = useState(false);

  const run = async (q: string) => {
    const term = q.trim();
    if (!term) return;
    setQuery(term);
    setBusy(true);
    try {
      setResults(await api.search(term));
    } catch {
      setResults([]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="card p-6">
        <h2 className="mb-1 text-lg font-semibold">Semantic search</h2>
        <p className="mb-4 text-sm text-current/60">
          Vector search over the catalog, with keyword fallback.
        </p>
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-current/40" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && run(query)}
              placeholder="Search by description, brand, or features"
              className="input pl-9"
            />
          </div>
          <button onClick={() => run(query)} disabled={busy} className="btn-primary">
            {busy ? <Spinner className="text-white" /> : <Search className="h-4 w-4" />}
            Search
          </button>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button key={s} onClick={() => run(s)} className="chip hover:opacity-80">
              {s}
            </button>
          ))}
        </div>
      </div>

      {results !== null &&
        (results.length === 0 ? (
          <EmptyState icon={SearchX} title="No matches" subtitle="Try different or broader terms." />
        ) : (
          <>
            <p className="text-sm text-current/60">{results.length} results</p>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {results.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
          </>
        ))}
    </div>
  );
}
