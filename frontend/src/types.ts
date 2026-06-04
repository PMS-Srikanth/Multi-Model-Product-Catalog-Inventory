export interface Product {
  id: number;
  name: string;
  brand: string | null;
  category: string | null;
  description: string | null;
  price: number | null;
  quantity: number;
  image_url: string | null;
  attributes?: Record<string, unknown>;
}

export interface Stats {
  total_products: number;
  low_stock_threshold: number;
  low_stock_count: number;
}

export interface IngestResult {
  message: string;
  file: string;
  ocr_text: string;
  product: Product & { attributes: Record<string, unknown> };
}

export type View = "dashboard" | "catalog" | "ingest" | "search" | "chat";
