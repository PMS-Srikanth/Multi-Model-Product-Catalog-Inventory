import { useEffect, useRef, useState } from "react";
import { Bot, Send, User } from "lucide-react";
import { clsx } from "clsx";
import { api } from "../api";
import { Spinner } from "./ui";

interface Msg {
  role: "user" | "agent";
  text: string;
}

const PROMPTS = [
  "How many keyboards do I have?",
  "Which products are low on stock?",
  "List all products with quantity",
  "Total products in inventory"
];

export function ChatView() {
  const [input, setInput] = useState("");
  const [log, setLog] = useState<Msg[]>([]);
  const [busy, setBusy] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [log, busy]);

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || busy) return;
    setInput("");
    setLog((prev) => [...prev, { role: "user", text: message }]);
    setBusy(true);
    try {
      const answer = await api.chat(message);
      setLog((prev) => [...prev, { role: "agent", text: answer }]);
    } catch {
      setLog((prev) => [...prev, { role: "agent", text: "Something went wrong. Check backend logs." }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card flex h-[calc(100vh-11rem)] flex-col p-0">
      <div className="flex items-center gap-2 border-b border-black/5 dark:border-white/10 px-5 py-4">
        <Bot className="h-5 w-5 text-ember" />
        <h2 className="font-semibold">Inventory assistant</h2>
      </div>

      <div className="flex-1 space-y-4 overflow-auto px-5 py-4">
        {log.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
            <Bot className="h-10 w-10 text-current/30" />
            <p className="text-current/60">Ask about stock levels, counts, or specific products.</p>
            <div className="flex flex-wrap justify-center gap-2">
              {PROMPTS.map((p) => (
                <button key={p} onClick={() => send(p)} className="chip hover:opacity-80">
                  {p}
                </button>
              ))}
            </div>
          </div>
        )}

        {log.map((m, i) => (
          <div
            key={i}
            className={clsx("flex items-start gap-2.5 animate-fade-in", m.role === "user" && "flex-row-reverse")}
          >
            <div
              className={clsx(
                "flex h-8 w-8 shrink-0 items-center justify-center rounded-full",
                m.role === "user" ? "bg-ember text-white" : "bg-black/10 dark:bg-white/10"
              )}
            >
              {m.role === "user" ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
            </div>
            <div
              className={clsx(
                "max-w-[75%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm",
                m.role === "user"
                  ? "rounded-tr-sm bg-ember text-white"
                  : "rounded-tl-sm bg-black/5 dark:bg-white/10"
              )}
            >
              {m.text}
            </div>
          </div>
        ))}

        {busy && (
          <div className="flex items-center gap-2 text-sm text-current/50">
            <Spinner /> Thinking…
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div className="flex gap-2 border-t border-black/5 dark:border-white/10 px-5 py-4">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send(input)}
          placeholder="Ask a question about your inventory…"
          className="input"
        />
        <button onClick={() => send(input)} disabled={busy} className="btn-primary">
          <Send className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
