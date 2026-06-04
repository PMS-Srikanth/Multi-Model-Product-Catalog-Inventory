import { useCallback, useRef, useState } from "react";
import { CheckCircle2, ImageUp, ScanText, Sparkles, UploadCloud, XCircle } from "lucide-react";
import { clsx } from "clsx";
import { api } from "../api";
import type { IngestResult } from "../types";
import { Spinner } from "./ui";

export function Ingest({ onIngested }: { onIngested: () => void }) {
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [result, setResult] = useState<IngestResult | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback(
    async (file: File) => {
      setError(null);
      setResult(null);
      setPreview(URL.createObjectURL(file));
      setBusy(true);
      try {
        const res = await api.ingest(file);
        setResult(res);
        onIngested();
      } catch (e) {
        setError(e instanceof Error ? e.message : "Upload failed");
      } finally {
        setBusy(false);
      }
    },
    [onIngested]
  );

  const clip = result?.product.attributes?.clip_label as string | undefined;
  const clipScore = result?.product.attributes?.clip_score as number | undefined;

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          const file = e.dataTransfer.files?.[0];
          if (file) handleFile(file);
        }}
        onClick={() => inputRef.current?.click()}
        className={clsx(
          "card flex cursor-pointer flex-col items-center justify-center gap-3 p-10 text-center transition",
          dragging ? "border-ember bg-ember/5" : "hover:border-ember/40"
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) handleFile(file);
          }}
        />
        {preview ? (
          <img src={preview} alt="preview" className="max-h-48 rounded-xl object-contain" />
        ) : (
          <UploadCloud className="h-12 w-12 text-ember" />
        )}
        <div>
          <p className="font-semibold">Drop a product image or invoice</p>
          <p className="text-sm text-current/60">or click to browse — OCR + CLIP run automatically</p>
        </div>
        {busy && (
          <span className="flex items-center gap-2 text-sm text-ember">
            <Spinner /> Processing image…
          </span>
        )}
      </div>

      <div className="card p-6">
        <div className="mb-4 flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-ember" />
          <h2 className="font-semibold">Extraction result</h2>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-xl bg-red-500/10 px-3 py-2 text-sm text-red-600 dark:text-red-400">
            <XCircle className="h-4 w-4" /> {error}
          </div>
        )}

        {!error && !result && (
          <p className="text-sm text-current/60">
            Upload an image to see the detected product, OCR text, and image classification.
          </p>
        )}

        {result && (
          <div className="space-y-4 animate-fade-in">
            <div className="flex items-center gap-2 text-sm text-emerald-600 dark:text-emerald-400">
              <CheckCircle2 className="h-4 w-4" /> Ingested as “{result.product.name}”
            </div>

            <dl className="grid grid-cols-2 gap-3 text-sm">
              <Field label="Name" value={result.product.name} />
              <Field label="Category" value={result.product.category || "—"} />
              <Field label="Brand" value={result.product.brand || "—"} />
              <Field label="Quantity" value={String(result.product.quantity)} />
            </dl>

            <div>
              <div className="mb-1 flex items-center gap-2 text-sm font-medium text-current/70">
                <ScanText className="h-4 w-4" /> OCR text
              </div>
              <pre className="max-h-28 overflow-auto whitespace-pre-wrap rounded-xl bg-black/5 dark:bg-white/5 p-3 text-xs">
                {result.ocr_text || "(none detected)"}
              </pre>
            </div>

            <div className="flex items-center gap-2">
              <ImageUp className="h-4 w-4 text-current/70" />
              <span className="text-sm text-current/70">CLIP label:</span>
              {clip ? (
                <span className="chip">
                  {clip}
                  {clipScore != null ? ` · ${(clipScore * 100).toFixed(0)}%` : ""}
                </span>
              ) : (
                <span className="text-sm text-current/50">not classified</span>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-black/5 dark:bg-white/5 px-3 py-2">
      <dt className="text-xs text-current/50">{label}</dt>
      <dd className="truncate font-medium" title={value}>
        {value}
      </dd>
    </div>
  );
}
