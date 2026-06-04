import { Boxes, ImageUp, LayoutDashboard, MessageSquare, Moon, Search, Sun, X } from "lucide-react";
import { clsx } from "clsx";
import type { View } from "../types";

const NAV: { id: View; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "catalog", label: "Catalog", icon: Boxes },
  { id: "ingest", label: "Ingest", icon: ImageUp },
  { id: "search", label: "Search", icon: Search },
  { id: "chat", label: "Chat", icon: MessageSquare }
];

export function Sidebar({
  view,
  setView,
  dark,
  toggleDark,
  open,
  setOpen
}: {
  view: View;
  setView: (v: View) => void;
  dark: boolean;
  toggleDark: () => void;
  open: boolean;
  setOpen: (o: boolean) => void;
}) {
  return (
    <>
      {open && (
        <div className="fixed inset-0 z-20 bg-black/40 md:hidden" onClick={() => setOpen(false)} />
      )}
      <aside
        className={clsx(
          "fixed inset-y-0 left-0 z-30 flex w-64 flex-col border-r border-black/5 dark:border-white/10",
          "bg-white/70 dark:bg-white/5 backdrop-blur-xl px-4 py-6 transition-transform md:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="mb-8 flex items-center justify-between px-2">
          <div className="flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-ember text-white shadow-glow">
              <Boxes className="h-5 w-5" />
            </div>
            <div className="leading-tight">
              <p className="font-bold">Inventory</p>
              <p className="text-xs text-current/50">Agent</p>
            </div>
          </div>
          <button className="md:hidden" onClick={() => setOpen(false)}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1">
          {NAV.map((item) => (
            <button
              key={item.id}
              onClick={() => {
                setView(item.id);
                setOpen(false);
              }}
              className={clsx("nav-item w-full", view === item.id && "nav-item-active")}
            >
              <item.icon className="h-5 w-5" />
              {item.label}
            </button>
          ))}
        </nav>

        <button onClick={toggleDark} className="nav-item w-full">
          {dark ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
          {dark ? "Light mode" : "Dark mode"}
        </button>
      </aside>
    </>
  );
}
