# InventoryHero

Paste a product URL and find out whether it's **in stock** — with a screenshot of the page as proof.

InventoryHero loads the page in a headless browser, reads the verdict straight from the site's own data, and shows you the product name, price, details, and *why* it reached its conclusion. Day 04 of Savion's [100 Day AI Build Challenge](https://www.100dayaichallenge.com/share/savion).

## Features

- **Real verdicts, no guessing.** Reads schema.org structured data first (exact `in stock` / `out of stock`), then falls back to scanning the page's buttons and text.
- **Variant-aware.** On multi-variant stores (e.g. Shopify), it checks the specific variant in the URL (`?variant=...`), so a sold-out color doesn't mislabel the one you're viewing.
- **Shows its work.** Every result includes a provenance line explaining which signal drove the verdict, plus a viewport **screenshot of the page as evidence**.
- **Deterministic.** No LLM, no API keys — just structured data and heuristics.

## Screenshot

![screenshot](./public/screenshot.png)

## How it works

Two local processes:

- **UI** — a Next.js app (this folder) on `http://localhost:3000`.
- **Scanner** — a Python FastAPI + Playwright service in [`scanner/`](./scanner) on `http://localhost:8000`. It launches one headless Chromium, loads the URL, screenshots the viewport, and returns a structured verdict.

The UI POSTs the URL to the scanner and renders the result.

## Install

```bash
git clone https://github.com/Still-InFrame/day-04-inventoryhero.git
cd day-04-inventoryhero
npm install
```

Then run **both** processes in separate terminals:

```bash
# Terminal 1 — the scanner (creates a venv, installs deps + Chromium, starts on :8000)
cd scanner && ./run.sh

# Terminal 2 — the UI (starts on :3000)
npm run dev
```

Open **http://localhost:3000** and paste a product URL.

> **Tip:** stubborn site? Run the scanner headed to watch it live: `SCANNER_HEADLESS=false ./run.sh`.

## Notes & limitations

- **Local only** by design — Playwright needs a real Chromium binary that doesn't fit serverless hosting.
- **Large retailers with anti-bot protection** (Best Buy, Amazon, Walmart, Target) detect the headless browser and won't scan. InventoryHero shines on independent, Shopify, and WooCommerce stores. The UI tells you when a site blocks it.

## Stack

Next.js (App Router) · TypeScript · Tailwind CSS · Python · FastAPI · Playwright

---

Part of the [100 Day AI Build Challenge](https://www.100dayaichallenge.com/share/savion).
