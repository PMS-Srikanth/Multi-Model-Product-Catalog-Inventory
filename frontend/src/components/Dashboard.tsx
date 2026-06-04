import { useMemo } from "react";
import { AlertTriangle, Boxes, Layers, PackageCheck, TrendingUp } from "lucide-react";
import type { Product, Stats } from "../types";
import { BarChart, Donut, type Slice } from "./charts";
import { ProductCard, StatCard } from "./ui";

const LOW_STOCK = 5;

export function Dashboard({ products, stats }: { products: Product[]; stats: Stats | null }) {
  const { byCategoryStock, byCategoryCount, totalUnits, lowStock } = useMemo(() => {
    const stock = new Map<string, number>();
    const count = new Map<string, number>();
    let units = 0;
    for (const p of products) {
      const cat = p.category || "Uncategorized";
      stock.set(cat, (stock.get(cat) || 0) + p.quantity);
      count.set(cat, (count.get(cat) || 0) + 1);
      units += p.quantity;
    }
    const top = (m: Map<string, number>): Slice[] =>
      [...m.entries()]
        .map(([label, value]) => ({ label, value }))
        .sort((a, b) => b.value - a.value)
        .slice(0, 8);
    return {
      byCategoryStock: top(stock),
      byCategoryCount: top(count),
      totalUnits: units,
      lowStock: [...products]
        .filter((p) => p.quantity <= LOW_STOCK)
        .sort((a, b) => a.quantity - b.quantity)
        .slice(0, 6)
    };
  }, [products]);

  const categories = new Set(products.map((p) => p.category || "Uncategorized")).size;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          icon={Boxes}
          label="Total products"
          value={stats?.total_products ?? products.length}
          hint="Distinct catalog entries"
        />
        <StatCard
          icon={PackageCheck}
          label="Units in stock"
          value={totalUnits}
          accent="text-emerald-500"
          hint="Summed across all products"
        />
        <StatCard
          icon={AlertTriangle}
          label="Low stock"
          value={stats?.low_stock_count ?? lowStock.length}
          accent="text-amber-500"
          hint={`≤ ${stats?.low_stock_threshold ?? LOW_STOCK} units`}
        />
        <StatCard
          icon={Layers}
          label="Categories"
          value={categories}
          accent="text-indigo-500"
          hint="Active product groups"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="card p-6 lg:col-span-3">
          <div className="mb-5 flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-ember" />
            <h2 className="font-semibold">Stock by category</h2>
          </div>
          <BarChart data={byCategoryStock} />
        </div>
        <div className="card p-6 lg:col-span-2">
          <h2 className="mb-5 font-semibold">Products by category</h2>
          <Donut data={byCategoryCount.slice(0, 6)} />
        </div>
      </div>

      <div className="card p-6">
        <div className="mb-5 flex items-center gap-2">
          <AlertTriangle className="h-5 w-5 text-amber-500" />
          <h2 className="font-semibold">Low stock alerts</h2>
        </div>
        {lowStock.length === 0 ? (
          <p className="text-sm text-current/60">Everything is well stocked. 🎉</p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {lowStock.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
