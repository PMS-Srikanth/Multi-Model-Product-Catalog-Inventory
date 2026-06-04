import { useMemo, useState } from "react";
import { PackageSearch, Search } from "lucide-react";
import type { Product } from "../types";
import { EmptyState, ProductCard } from "./ui";

type SortKey = "recent" | "name" | "price-desc" | "stock-asc";

export function Catalog({ products }: { products: Product[] }) {
  const [filter, setFilter] = useState("");
  const [category, setCategory] = useState("all");
  const [sort, setSort] = useState<SortKey>("recent");

  const categories = useMemo(
    () => ["all", ...[...new Set(products.map((p) => p.category || "Uncategorized"))].sort()],
    [products]
  );

  const visible = useMemo(() => {
    const term = filter.trim().toLowerCase();
    let list = products.filter((p) => {
      const matchesCat = category === "all" || (p.category || "Uncategorized") === category;
      const matchesTerm =
        !term ||
        [p.name, p.brand, p.category, p.description]
          .filter(Boolean)
          .some((field) => field!.toLowerCase().includes(term));
      return matchesCat && matchesTerm;
    });
    const sorters: Record<SortKey, (a: Product, b: Product) => number> = {
      recent: (a, b) => b.id - a.id,
      name: (a, b) => a.name.localeCompare(b.name),
      "price-desc": (a, b) => (b.price ?? 0) - (a.price ?? 0),
      "stock-asc": (a, b) => a.quantity - b.quantity
    };
    return [...list].sort(sorters[sort]);
  }, [products, filter, category, sort]);

  return (
    <div className="space-y-5">
      <div className="card flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-current/40" />
          <input
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter by name, brand, description…"
            className="input pl-9"
          />
        </div>
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="input sm:w-48">
          {categories.map((c) => (
            <option key={c} value={c}>
              {c === "all" ? "All categories" : c}
            </option>
          ))}
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value as SortKey)} className="input sm:w-44">
          <option value="recent">Newest first</option>
          <option value="name">Name (A–Z)</option>
          <option value="price-desc">Price (high–low)</option>
          <option value="stock-asc">Stock (low–high)</option>
        </select>
      </div>

      <p className="text-sm text-current/60">
        Showing <span className="font-semibold text-current">{visible.length}</span> of {products.length} products
      </p>

      {visible.length === 0 ? (
        <EmptyState icon={PackageSearch} title="No products match" subtitle="Try a different filter or category." />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {visible.map((p) => (
            <ProductCard key={p.id} product={p} />
          ))}
        </div>
      )}
    </div>
  );
}
