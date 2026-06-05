# CLAUDE.md

Session-continuity doc. Auto-loaded as project instructions at session start. Re-read at session start; propose appends to Project status / Changelog / Gotchas / Open threads when triggers fire (see Maintenance triggers). No secrets in this file.

## Project

Day 04 of Savion's 100 Day AI Build Challenge (one new app per day for 100 days). Single user (Savion).

- **inventoryhero** — paste a product URL; a headless Playwright instance scans the page and reports whether it's in stock, with the product name/price/details and a screenshot of the page as evidence. Local-only.
- Stack: Next.js + TypeScript + Tailwind (App Router) UI **+ a separate Python FastAPI + Playwright scanner service** (`scanner/`). Two processes, localhost only.
- Dev commands: **Terminal 1** `cd scanner && ./run.sh` (scanner on :8000) — **Terminal 2** `npm run dev` (UI on :3000). Build/lint: `npm run build` / `npm run lint`.
- Scaffolded: 2026-06-04

## Challenge context (constant across all 100 days)

- Each app is self-contained: its own folder (`day-NN-slug`), its own git repo, its own optional deploy. Apps do NOT share a codebase.
- The tracker at **https://100dayaichallenge.com** is a separate hub — log each finished app there with its repo + demo link. This project does not touch the tracker's code.
- **Ship it (per-app, after the app works) — two helper scripts the scaffolder dropped in:**
  - **`./backup.sh`** → creates this app's GitHub repo + pushes (gh CLI + SSH key). Public by default (build-in-public); `./backup.sh --private` for private; `./backup.sh "message"` sets the commit message. Re-run anytime to push new commits.
  - **`./deploy.sh`** (web apps only) → deploys to Vercel + attaches `<slug>.100dayaichallenge.com` (auto DNS + SSL, since Vercel runs the domain's DNS).
  - Not every app needs deploying; a GitHub repo link is a fine demo.
- Not every app needs deploying. The challenge is to BUILD one a day; a repo link is a valid demo. Don't let "must deploy" threaten the streak.
- **Supabase apps share the "100-day-sandbox" project** (`byvkbrctizkhaoitxlkx`), separate from the tracker's project. `new-day.sh` already pre-filled `.env.local`, so this app connects on first `npm run dev`. To add data: create THIS app's tables in the sandbox SQL editor, **prefixing names per app** (`<slug>_*`) to keep it tidy; RLS isolates per user. **Auth is fully wired on the sandbox** (Google enabled, reusing the Day-1 OAuth client; a `https://*.100dayaichallenge.com/**` wildcard redirect covers every subdomain app) — so `web+supabase+auth` apps log in with NO per-app auth setup. Just deploy and sign in via the app's `*.100dayaichallenge.com` subdomain (not the raw `*.vercel.app` URL). An app for **real external users** should get its own Supabase project instead of the shared sandbox.

## Publishing (when the app is done and ready for the public)

Say "publish it" → Claude does steps 1–2, then runs the script in step 3.

1. **Trim dead weight.** Run `npx --yes --cache /tmp/npm-cache knip` to find unused files, deps, and exports. Review the report and remove only what is *genuinely* unused — confirm nothing references it (watch for dynamic imports, asset paths in JSX/CSS, config). Also drop leftover scaffold boilerplate (unused default SVGs/favicon if replaced). NEVER blind-delete from the report — judgment required.
2. **Write README.md** so a stranger gets it at a glance:
   - What the app does + key features
   - `## Screenshot` embedding `![screenshot](./public/screenshot.png)` (publish.sh generates the image)
   - `## Install` with: `git clone https://github.com/Still-InFrame/<this-folder>.git`, then `npm install`, then the run command
   - The stack, and a link to the tracker: https://www.100dayaichallenge.com/share/savion
3. **Run `./publish.sh`.** It (a) hard-gates on a **dual-engine secret scan** of staged content — `betterleaks` (broad ruleset) **plus** a native check for Supabase's `sb_secret_`/`sb_publishable_` keys (betterleaks has no rule for those yet, verified 2026-06 — it would let them through); either engine aborts the push; (b) screenshots the running app into `public/screenshot.png` (web apps); (c) creates the PUBLIC GitHub repo + pushes. No `--validation` flag, so the scan makes zero network calls.

Secrets live ONLY in `.env.local` (gitignored), read via `process.env` — never hardcode them. publish.sh blocks the push if any slip into tracked files. (`./backup.sh` stays the quick checkpoint push during the build; `./publish.sh` is the full go-public flow.)

## Working agreements

Behavior overrides — constant for Savion across every project. Adjust per-project only if he says so.

- Communication: verbose. Walk through reasoning before/after meaningful actions; show options considered. One or two sentences of explanation by default, more when novel or risky.
- Decisions with real tradeoffs: present 2–3 options, mark one Recommended, wait for Savion (use AskUserQuestion). Don't pick silently.
- Engineering honesty: push back when something is off — scope creep, over-engineering, premature abstraction, choices that hurt later. Don't sugarcoat.
- Diagnose root cause before patching. Don't paper over symptoms.
- Comments explain WHY, not WHAT. No emoji in code or docs (product/UI emoji is fine — it's not author voice).
- Match scope of action to scope of request. Don't add features beyond what was asked.
- Git: initialize early and push to GitHub for backup (the only Day-1 regret would have been losing un-backed-up work). Don't proactively commit without being asked; commit at meaningful checkpoints when Savion asks. Never amend, never force-push.
- Default later challenge days to LIGHTER scope than a full MVP unless Savion explicitly asks for max — Day 1 was special.

## Maintenance triggers

Read every session. Propose updates to this file when ANY fire — don't wait to be asked.

- **SESSION-START RULE:** re-read Project status before the first user message. If anything is In flight, surface it in one sentence and ask whether to continue or pivot. Don't assume continuation.
- **PROJECT STATUS:** work starts → "Add to In flight?"; work completes → "Move to Recently shipped + Changelog?"; "park it" → Parked; external blocker → Blocked (with reason + what unblocks).
- **CHANGELOG:** a feature shipped, a >15-min bug fix, an A-over-B architecture decision, a schema/contract change, or a change spanning multiple files. Record WHY, not just what.
- **GOTCHA:** a non-obvious framework/API quirk, an undocumented constraint that bit us, a race/timing bug, a TS/build edge case. Test: "would future-cold-me re-introduce this bug without a note?"
- **OPEN THREAD:** a temporary workaround replacing a real fix, a known limitation, an unresolved investigation (chronic caveats on existing code — distinct from in-motion Project status).
- **WORKING AGREEMENT:** Savion corrects the same thing twice, says "from now on do X," or "remember this."
- **CONVERSATIONAL CUES:** "this was tricky"/"I always forget this" → Gotcha; "park it" → Parked; "I'm stuck on/blocked by" → Blocked; re-asking something you should know → a missing entry; "we tried X, it didn't work" → Gotcha (what AND why).
- **PROACTIVITY:** after each meaningful unit of work, scan back; if a trigger fired, surface the proposal in one sentence (Savion can decline — ask anyway).
- **NEGATIVE RULE — don't pad:** typos, obvious one-liners, whitespace, reverts of just-tried things do NOT belong here. Bar = "would future-cold-me benefit?"

## Project status

### In flight
(none yet)

### Blocked
(none)

### Parked
(none)

### Recently shipped
- **2026-06-04 — InventoryHero MVP, working end-to-end.** Next.js UI + Python FastAPI/Playwright scanner. Both verdict paths (JSON-LD structured data, text/button heuristics) and both states (in/out of stock) verified live against real sites, including the evidence screenshot. Local only; not yet pushed to GitHub.

## Changelog

Format — date, title, root cause/motivation, plumbing (files), tradeoffs. Reading cold, future-me must understand WHY.

- **2026-06-04**: Project scaffolded from the 100-day starter template.
- **2026-06-04 — Fixed variant false-negative in JSON-LD parsing.** A Shopify multi-variant page (`nectarlife.com/products/fat-cat-soap`) reported "out of stock" while the selected variant was buyable. Root cause: each variant is its own `offers[]` entry with its own availability, and `parse_jsonld` took the FIRST offer (an out-of-stock variant) ignoring the URL's `?variant=`. Fix (`scanner/extract.py` `_apply_offers`, `scanner/main.py` `_variant_id`): match the offer whose `url`/`@id` contains `variant=<id>`; with no specific variant, aggregate (in_stock if ANY variant is in stock). Signal now names the matched variant for transparency. Verified all four nectarlife variants + single-offer regressions.
- **2026-06-04 — Added `--disable-http2` launch flag + friendly error mapping.** Best Buy surfaced `net::ERR_HTTP2_PROTOCOL_ERROR`; the flag forces HTTP/1.1 and fixes that class of connection failures (`scanner/main.py` `_LAUNCH_ARGS`). Anti-bot sites then time out instead — `_friendly_error()` maps raw `net::ERR_*` to human guidance.
- **2026-06-04 — Built InventoryHero (stock checker).** Two-process local architecture: Next UI (`app/page.tsx`) POSTs a URL to a Python FastAPI+Playwright service (`scanner/`) that loads the page headless, screenshots the viewport, and returns a deterministic verdict. WHY two processes / no deploy: Playwright needs a real Chromium binary (~hundreds of MB) that doesn't fit Vercel serverless, so this is local-only by design (repo link is the demo). WHY deterministic (no LLM): Savion chose JSON-LD + text heuristics — schema.org `offers.availability` is exact when present; button/markdown keyword scan is the fallback. The UI shows *which* signal drove the verdict (provenance line) for trust. Headless is env-flagged (`SCANNER_HEADLESS`) so headed is one variable away, not a refactor.

## Open threads

- **Large retailers with anti-bot (Best Buy, Amazon, Walmart, Target) won't scan** — they detect headless Chromium and hang the connection (`ERR_TIMED_OUT`). Known/accepted limitation; the tool is aimed at the long tail of normal Shopify/WooCommerce/independent stores. A future upgrade path would be `playwright-stealth` or headed mode, deliberately deferred. The UI surfaces a clear "try another store" message via `_friendly_error()`.

## Gotchas

Pre-seeded machine/environment lessons (true on this Mac regardless of app). Add project-specific ones as they come up.

- **npm global installs fail on this machine.** `npm i -g <pkg>` hits EACCES in `~/.npm/_cacache` (root-owned files) AND needs root for the global prefix. Don't use `sudo` (needs a password). Workaround: run CLIs via `npx --yes --cache /tmp/npm-vercel-cache <pkg>@latest <cmd>` — the `--cache` flag dodges the corrupted cache, npx dodges the global prefix.
- **The login shell is zsh; `$VAR` holding a multi-word command does NOT word-split.** `P='npx ... cli'; $P run` fails ("no such file or directory: npx ... cli"). Write the full command inline, or use `${=P}`.
- **`create-next-app` (and similar) reject folder names with spaces/capitals** — they derive the npm package name from the folder. Day folders are already named URL-safe (`day-NN-slug`) by the starter script, so this is avoided as long as you scaffold INTO this folder (e.g. `create-next-app .`).
- **If a `package-lock.json` exists at `/Users/savionsmith/` (outside the project),** Next/Turbopack may pick the wrong workspace root. Fix with `turbopack.root: __dirname` in `next.config.ts` (only relevant for Next apps).
- **System Python is 3.9.6 — no `X | None` type syntax.** PEP 604 unions in annotations need 3.10+; on 3.9 they crash Pydantic model evaluation at import. Use `typing.Optional[...]` in the scanner. (See `scanner/main.py`, `scanner/extract.py`.)
- **ESLint flat config does NOT read `.gitignore`** and only ignores `node_modules` by default — NOT a Python `.venv`. Adding `scanner/.venv` made `npm run lint` crawl Playwright's bundled driver JS and emit ~10k errors. Fix: `globalIgnores(["scanner/**"])` in `eslint.config.mjs`. Any future in-repo venv/vendored dir needs an explicit ignore.
- **Shopify (and similar) embed one JSON-LD `offers[]` entry PER variant, each with its own `availability`.** Reading the first offer gives a wrong verdict when variants differ in stock. Match the offer by the URL's `?variant=<id>` (against offer `url`/`@id`); fall back to "in stock if any variant is" when no variant is specified. See `_apply_offers` in `scanner/extract.py`.
- **Headless Chromium + some CDNs = `net::ERR_HTTP2_PROTOCOL_ERROR` on `goto`.** The HTTP/2 handshake gets rejected before the page loads. Fix: launch with `--disable-http2` (in `_LAUNCH_ARGS`, `scanner/main.py`) to force HTTP/1.1. Rescues a whole class of sites. NOTE: this only fixes the *connection*; sites with real anti-bot (Best Buy etc.) then fail with `ERR_TIMED_OUT` instead — that's blocking, not fixable here. `_friendly_error()` maps both to human messages.
- **`markdownify`'s `strip=[...]` removes the tag but KEEPS its inner text.** So stripping `nav`/`footer` still leaks their text into the markdown. To actually drop noise *content*, remove the nodes from the DOM first (we do it browser-side in the Playwright `page.evaluate` probe, cloning `document.body` and `.remove()`-ing chrome before reading `innerHTML`). Safe because buttons are scanned off the live DOM separately.

## Architecture

Two independent local processes, no shared code:

- **UI** — `app/page.tsx` (single client component). Form → `POST {SCANNER_URL}/scan {url}` → renders a result card (color-coded availability badge, name/price/details, provenance line, evidence `<img>` from a base64 data URL). Scanner base URL from `NEXT_PUBLIC_SCANNER_URL`, default `http://localhost:8000`.
- **Scanner** — `scanner/main.py` (FastAPI). Lifespan launches ONE shared Chromium (reused across scans; `SCANNER_HEADLESS` env, default headless). Per `/scan`: regex-validate URL → fresh context (realistic UA, 1280×800) → `goto` (domcontentloaded + brief networkidle) → viewport screenshot (base64 data URL) → one `page.evaluate` probe pulling JSON-LD scripts, button/element texts, meta/title/h1, and cleaned body HTML → build `ScanResult` → close context.
- **Verdict precedence** (`scanner/extract.py`): JSON-LD `offers.availability` (authoritative) → button-text scan → cleaned-markdown keyword scan → `unknown`. Each result reports its `source` + matched `signal`.

## Key files

| Purpose | File |
|---|---|
| UI: form + result card (client component) | `app/page.tsx` |
| Scanner API: FastAPI app, /scan, browser lifespan, JS page-probe | `scanner/main.py` |
| Extraction: JSON-LD parse, availability normalize, heuristics, markdown | `scanner/extract.py` |
| Scanner boot helper (venv + deps + Chromium + uvicorn) | `scanner/run.sh` |
| Preview/dev server config for the UI | `.claude/launch.json` |
