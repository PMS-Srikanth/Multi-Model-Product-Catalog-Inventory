import { useCallback, useEffect, useState } from "react";
import { Menu, RefreshCw } from "lucide-react";
import { api } from "./api";
import type { Product, Stats, View } from "./types";
import { Sidebar } from "./components/Sidebar";
import { Dashboard } from "./components/Dashboard";
import { Catalog } from "./components/Catalog";
import { Ingest } from "./components/Ingest";
import { SearchView } from "./components/SearchView";
import { ChatView } from "./components/ChatView";
import { Spinner } from "./components/ui";

const TITLES: Record<View, { title: string; subtitle: string }> = {
  dashboard: { title: "Dashboard", subtitle: "Live overview of your catalog and stock health." },
  catalog: { title: "Catalog", subtitle: "Browse, filter, and sort every product." },
  ingest: { title: "Ingest", subtitle: "Add products from images with OCR and CLIP." },
  search: { title: "Search", subtitle: "Semantic discovery across the inventory." },
  chat: { title: "Chat", subtitle: "Ask questions about your stock in natural language." }
};

export default function App() {
  const [view, setView] = useState<View>("dashboard");
  const [products, setProducts] = useState<Product[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [dark, setDark] = useState(
    () => localStorage.getItem("theme") === "dark" ||
      (!localStorage.getItem("theme") && window.matchMedia("(prefers-color-scheme: dark)").matches)
  );

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);

  const refresh = useCallback(async () => {
    try {
      const [p, s] = await Promise.all([api.getProducts(), api.getStats()]);
      setProducts(p);
      setStats(s);
    } catch {
      // keep last good data; UI stays usable
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const interval = window.setInterval(refresh, 10000);
    return () => window.clearInterval(interval);
  }, [refresh]);

  const meta = TITLES[view];

  return (
    <div className="min-h-screen">
      <Sidebar
        view={view}
        setView={setView}
        dark={dark}
        toggleDark={() => setDark((d) => !d)}
        open={sidebarOpen}
        setOpen={setSidebarOpen}
      />

      <main className="md:pl-64">
        <header className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-black/5 dark:border-white/10 bg-sand/70 dark:bg-ink/70 px-5 py-4 backdrop-blur-xl md:px-8">
          <div className="flex items-center gap-3">
            <button className="md:hidden" onClick={() => setSidebarOpen(true)}>
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-xl font-bold tracking-tight md:text-2xl">{meta.title}</h1>
              <p className="hidden text-sm text-current/60 sm:block">{meta.subtitle}</p>
            </div>
          </div>
          <button onClick={refresh} className="btn-ghost" title="Refresh data">
            {loading ? <Spinner /> : <RefreshCw className="h-4 w-4" />}
            <span className="hidden sm:inline">Refresh</span>
          </button>
        </header>

        <div className="px-5 py-6 md:px-8">
          {loading && products.length === 0 ? (
            <div className="flex items-center justify-center py-24 text-current/50">
              <Spinner className="h-6 w-6" />
            </div>
          ) : (
            <div className="animate-fade-in">
              {view === "dashboard" && <Dashboard products={products} stats={stats} />}
              {view === "catalog" && <Catalog products={products} />}
              {view === "ingest" && <Ingest onIngested={refresh} />}
              {view === "search" && <SearchView />}
              {view === "chat" && <ChatView />}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
