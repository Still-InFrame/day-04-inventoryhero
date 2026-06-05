"""InventoryHero scanner — FastAPI + Playwright stock checker (local only).

Launches one shared Chromium at startup; each /scan opens a fresh context, loads the
URL, screenshots the viewport, and returns a deterministic in-stock verdict.
"""

import base64
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import List, Optional
from urllib.parse import parse_qs, urlparse

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from playwright.async_api import async_playwright
from pydantic import BaseModel

import extract

# Headless by default; set SCANNER_HEADLESS=false to watch a stubborn site live.
HEADLESS = os.environ.get("SCANNER_HEADLESS", "true").lower() not in ("false", "0", "no")
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)

# One page.evaluate pulls everything heuristics need in a single round trip.
_PAGE_PROBE = """
() => {
  const text = (sel) => Array.from(document.querySelectorAll(sel))
    .map(e => (e.innerText || e.value || e.getAttribute('aria-label') || '').trim())
    .filter(Boolean);
  const meta = (sel, attr = 'content') => {
    const el = document.querySelector(sel);
    return el ? (el.getAttribute(attr) || '').trim() : null;
  };
  // Cleaned body HTML for markdown: drop chrome/noise *content* (markdownify's strip
  // keeps inner text, so we must remove the nodes here). Buttons are scanned off the
  // live DOM separately, so losing them from the markdown is harmless.
  const body = document.body ? document.body.cloneNode(true) : null;
  if (body) {
    body.querySelectorAll('script,style,nav,footer,header,noscript,svg,form,iframe')
      .forEach(e => e.remove());
  }
  return {
    jsonld: Array.from(document.querySelectorAll('script[type="application/ld+json"]'))
      .map(e => e.textContent),
    buttons: text('button, [role=button], input[type=submit], a[class*=cart], '
      + '[class*=add-to-cart], [id*=add-to-cart], [class*=sold-out], [class*=availability]'),
    ogTitle: meta('meta[property="og:title"]'),
    title: document.title || null,
    h1: (document.querySelector('h1') || {}).innerText || null,
    metaDesc: meta('meta[name=description]') || meta('meta[property="og:description"]'),
    cleanHtml: body ? body.innerHTML : '',
  };
}
"""


class ScanRequest(BaseModel):
    url: str


class ScanResult(BaseModel):
    url: str
    product_name: Optional[str] = None
    details: Optional[str] = None
    price: Optional[str] = None
    availability: str = extract.UNKNOWN
    availability_label: str = extract.LABELS[extract.UNKNOWN]
    source: str = "none"
    signal: Optional[str] = None
    screenshot: Optional[str] = None
    scanned_at: str = ""
    error: Optional[str] = None


# Launch flags that widen site compatibility:
#  --disable-http2: many CDNs reject headless Chromium's HTTP/2 handshake outright
#    (net::ERR_HTTP2_PROTOCOL_ERROR before the page even loads); forcing HTTP/1.1 fixes it.
#  --disable-blink-features=AutomationControlled: hides the navigator.webdriver flag that
#    trips the simplest bot checks. (Not a bypass for serious anti-bot like Best Buy.)
_LAUNCH_ARGS = [
    "--disable-http2",
    "--disable-blink-features=AutomationControlled",
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    playwright = await async_playwright().start()
    app.state.browser = await playwright.chromium.launch(
        headless=HEADLESS, args=_LAUNCH_ARGS
    )
    try:
        yield
    finally:
        await app.state.browser.close()
        await playwright.stop()


app = FastAPI(title="InventoryHero Scanner", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _friendly_error(exc: Exception) -> str:
    """Turn a raw Playwright navigation error into a human-readable message."""
    msg = str(exc)
    if "ERR_TIMED_OUT" in msg or "Timeout" in msg:
        return (
            "The site didn't respond in time. Large retailers (Best Buy, Amazon, "
            "Walmart, Target) often block automated scanners — try an independent, "
            "Shopify, or WooCommerce store instead."
        )
    if "ERR_NAME_NOT_RESOLVED" in msg:
        return "Couldn't find that site — double-check the URL."
    if "ERR_CONNECTION" in msg or "ERR_ADDRESS" in msg:
        return "Couldn't connect to that site. It may be down or unreachable."
    if "ERR_CERT" in msg or "SSL" in msg:
        return "The site has an SSL/certificate problem and couldn't be loaded securely."
    if "ERR_HTTP2" in msg:
        return "The site rejected the browser connection."
    if "ERR_ABORTED" in msg or "ERR_BLOCKED" in msg:
        return "The site blocked the request (likely anti-bot protection)."
    return "Could not load the page. It may block automated scanners or be unavailable."


def _variant_id(url: str) -> Optional[str]:
    """Pull the ?variant= id (Shopify) so JSON-LD picks the offer the user is viewing."""
    try:
        values = parse_qs(urlparse(url).query).get("variant")
        return values[0] if values else None
    except Exception:
        return None


def _build_result(url: str, probe: dict, html: str, screenshot: Optional[str]) -> ScanResult:
    """Merge JSON-LD (authoritative) with heuristic fallbacks into a ScanResult."""
    jsonld = extract.parse_jsonld(probe.get("jsonld") or [], variant_id=_variant_id(url))
    markdown = extract.render_markdown(html)

    # Verdict: structured data wins; otherwise fall back to buttons + markdown.
    if jsonld.get("availability"):
        availability = jsonld["availability"]
        source = "structured_data"
        signal = jsonld.get("signal")
    else:
        availability, signal = extract.heuristic_availability(
            probe.get("buttons") or [], markdown
        )
        source = "heuristic" if signal else "none"

    # Prefer the clean product name (JSON-LD / og:title / h1) over the <title>, which
    # usually carries a " | Store Name" suffix.
    product_name = (
        jsonld.get("product_name")
        or probe.get("ogTitle")
        or probe.get("h1")
        or probe.get("title")
    )
    details = (
        jsonld.get("details")
        or extract.first_paragraph(markdown)
        or probe.get("metaDesc")
    )

    return ScanResult(
        url=url,
        product_name=product_name,
        details=details,
        price=jsonld.get("price"),
        availability=availability,
        availability_label=extract.LABELS.get(availability, extract.LABELS[extract.UNKNOWN]),
        source=source,
        signal=signal,
        screenshot=screenshot,
        scanned_at=_now(),
    )


@app.post("/scan", response_model=ScanResult)
async def scan(req: ScanRequest) -> ScanResult:
    url = req.url.strip()
    if not URL_RE.match(url):
        return ScanResult(
            url=url,
            scanned_at=_now(),
            error="Enter a valid http:// or https:// product URL.",
        )

    context = await app.state.browser.new_context(
        user_agent=USER_AGENT, viewport={"width": 1280, "height": 800}
    )
    page = await context.new_page()
    screenshot: Optional[str] = None
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=20000)
        # Brief settle for late-rendering price/availability widgets.
        try:
            await page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:
            pass

        raw = await page.screenshot()
        screenshot = "data:image/png;base64," + base64.b64encode(raw).decode("ascii")

        probe = await page.evaluate(_PAGE_PROBE)
        return _build_result(url, probe, probe.get("cleanHtml") or "", screenshot)
    except Exception as exc:  # navigation timeout, DNS failure, anti-bot block, etc.
        return ScanResult(
            url=url,
            screenshot=screenshot,
            scanned_at=_now(),
            error=_friendly_error(exc),
        )
    finally:
        await context.close()


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "headless": HEADLESS}
