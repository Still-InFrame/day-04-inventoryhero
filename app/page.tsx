"use client";

import { useState } from "react";

const SCANNER_URL =
  process.env.NEXT_PUBLIC_SCANNER_URL ?? "http://localhost:8000";

type Availability = "in_stock" | "out_of_stock" | "preorder" | "unknown";

type ScanResult = {
  url: string;
  product_name: string | null;
  details: string | null;
  price: string | null;
  availability: Availability;
  availability_label: string;
  source: "structured_data" | "heuristic" | "none";
  signal: string | null;
  screenshot: string | null;
  scanned_at: string;
  error: string | null;
};

const BADGE: Record<Availability, string> = {
  in_stock: "bg-green-100 text-green-800 ring-green-600/20",
  out_of_stock: "bg-red-100 text-red-800 ring-red-600/20",
  preorder: "bg-amber-100 text-amber-800 ring-amber-600/20",
  unknown: "bg-zinc-100 text-zinc-700 ring-zinc-500/20",
};

const SOURCE_LABEL: Record<ScanResult["source"], string> = {
  structured_data: "Verdict from the site's structured data",
  heuristic: "Verdict from the page",
  none: "Could not determine availability",
};

export default function Home() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleScan(e: React.FormEvent) {
    e.preventDefault();
    if (!url.trim() || loading) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch(`${SCANNER_URL}/scan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim() }),
      });
      if (!res.ok) throw new Error(`Scanner returned ${res.status}`);
      setResult((await res.json()) as ScanResult);
    } catch {
      setError(
        `Couldn't reach the scanner at ${SCANNER_URL}. Is it running? (cd scanner && ./run.sh)`,
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center bg-zinc-50 px-4 py-16 font-sans dark:bg-black">
      <main className="w-full max-w-2xl">
        <header className="mb-8 text-center">
          <h1 className="text-3xl font-semibold tracking-tight text-black dark:text-zinc-50">
            InventoryHero
          </h1>
          <p className="mt-2 text-zinc-600 dark:text-zinc-400">
            Paste a product URL — we&apos;ll check if it&apos;s in stock and show
            you the proof.
          </p>
        </header>

        <form onSubmit={handleScan} className="flex flex-col gap-3 sm:flex-row">
          <input
            type="url"
            inputMode="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://store.example.com/product/..."
            className="flex-1 rounded-lg border border-zinc-300 bg-white px-4 py-3 text-black outline-none focus:border-zinc-900 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-50 dark:focus:border-zinc-300"
          />
          <button
            type="submit"
            disabled={loading || !url.trim()}
            className="rounded-lg bg-zinc-900 px-6 py-3 font-medium text-white transition-colors hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-zinc-50 dark:text-black dark:hover:bg-zinc-300"
          >
            {loading ? "Scanning…" : "Check Stock"}
          </button>
        </form>

        {error && (
          <p className="mt-6 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700 dark:bg-red-950/40 dark:text-red-300">
            {error}
          </p>
        )}

        {result && <ResultCard result={result} />}
      </main>
    </div>
  );
}

function ResultCard({ result }: { result: ScanResult }) {
  if (result.error) {
    return (
      <div className="mt-8 rounded-xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-900">
        <p className="text-sm text-red-700 dark:text-red-300">{result.error}</p>
        {result.screenshot && <Screenshot src={result.screenshot} />}
      </div>
    );
  }

  return (
    <div className="mt-8 overflow-hidden rounded-xl border border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex flex-col gap-4 p-6">
        <div className="flex items-start justify-between gap-4">
          <h2 className="text-xl font-semibold text-black dark:text-zinc-50">
            {result.product_name ?? "Unknown product"}
          </h2>
          <span
            className={`shrink-0 rounded-full px-3 py-1 text-sm font-medium ring-1 ring-inset ${BADGE[result.availability]}`}
          >
            {result.availability_label}
          </span>
        </div>

        {result.price && (
          <p className="text-lg font-medium text-black dark:text-zinc-100">
            {result.price}
          </p>
        )}

        {result.details && (
          <p className="line-clamp-4 text-sm leading-6 text-zinc-600 dark:text-zinc-400">
            {result.details}
          </p>
        )}

        <p className="text-xs text-zinc-500 dark:text-zinc-500">
          {SOURCE_LABEL[result.source]}
          {result.signal ? ` — ${result.signal}` : ""}
        </p>
      </div>

      {result.screenshot && (
        <div className="border-t border-zinc-200 bg-zinc-50 p-4 dark:border-zinc-800 dark:bg-zinc-950">
          <p className="mb-2 text-xs font-medium uppercase tracking-wide text-zinc-500">
            Evidence
          </p>
          <Screenshot src={result.screenshot} />
        </div>
      )}

      <div className="flex items-center justify-between gap-2 border-t border-zinc-200 px-6 py-3 text-xs text-zinc-500 dark:border-zinc-800">
        <a
          href={result.url}
          target="_blank"
          rel="noopener noreferrer"
          className="truncate underline hover:text-zinc-800 dark:hover:text-zinc-300"
        >
          {result.url}
        </a>
        <span className="shrink-0">{formatTime(result.scanned_at)}</span>
      </div>
    </div>
  );
}

function Screenshot({ src }: { src: string }) {
  // Plain <img>: the source is a base64 data URL, which next/image can't optimize.
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={src}
      alt="Screenshot of the scanned product page"
      className="w-full rounded-lg border border-zinc-200 dark:border-zinc-800"
    />
  );
}

function formatTime(iso: string): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleString();
}
