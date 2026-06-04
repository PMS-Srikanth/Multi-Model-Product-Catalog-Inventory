import type { IngestResult, Product, Stats } from "./types";

const apiBase = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function jsonOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return (await res.json()) as T;
}

export const api = {
  base: apiBase,

  async getProducts(): Promise<Product[]> {
    return jsonOrThrow<Product[]>(await fetch(`${apiBase}/products`));
  },

  async getStats(): Promise<Stats> {
    return jsonOrThrow<Stats>(await fetch(`${apiBase}/stats`));
  },

  async createProduct(payload: Partial<Product>): Promise<Product> {
    return jsonOrThrow<Product>(
      await fetch(`${apiBase}/products`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      })
    );
  },

  async search(query: string): Promise<Product[]> {
    const data = await jsonOrThrow<{ results: Product[] }>(
      await fetch(`${apiBase}/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query })
      })
    );
    return data.results || [];
  },

  async chat(message: string): Promise<string> {
    const data = await jsonOrThrow<{ answer: string }>(
      await fetch(`${apiBase}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message })
      })
    );
    return data.answer;
  },

  async ingest(file: File): Promise<IngestResult> {
    const formData = new FormData();
    formData.append("image", file);
    return jsonOrThrow<IngestResult>(
      await fetch(`${apiBase}/ingest`, { method: "POST", body: formData })
    );
  }
};
