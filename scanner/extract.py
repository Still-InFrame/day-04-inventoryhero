"""Deterministic product extraction: schema.org JSON-LD first, then page heuristics.

No LLM. Everything here is fed content already pulled off the live Playwright page,
so these stay as pure, testable functions.
"""

import json
import re
from typing import List, Optional, Tuple

from markdownify import markdownify

# Canonical availability verdicts surfaced to the UI.
IN_STOCK = "in_stock"
OUT_OF_STOCK = "out_of_stock"
PREORDER = "preorder"
UNKNOWN = "unknown"

LABELS = {
    IN_STOCK: "In Stock",
    OUT_OF_STOCK: "Out of Stock",
    PREORDER: "Pre-order",
    UNKNOWN: "Unknown",
}

# schema.org availability tokens -> our verdict. We match on the trailing token so
# both the full URL (https://schema.org/InStock) and the bare value (InStock) work.
_SCHEMA_AVAILABILITY = {
    "instock": IN_STOCK,
    "instoreonly": IN_STOCK,
    "onlineonly": IN_STOCK,
    "limitedavailability": IN_STOCK,
    "outofstock": OUT_OF_STOCK,
    "soldout": OUT_OF_STOCK,
    "discontinued": OUT_OF_STOCK,
    "backorder": OUT_OF_STOCK,
    "preorder": PREORDER,
    "presale": PREORDER,
}

# Phrase lists for the text/element heuristics. Order matters only for the reported
# signal; out-of-stock is checked first because "notify me" pages often still render a
# disabled "add to cart" remnant.
_OUT_PHRASES = [
    "out of stock",
    "sold out",
    "currently unavailable",
    "no longer available",
    "notify me when",
    "email when available",
    "back in stock soon",
]
_IN_PHRASES = [
    "add to cart",
    "add to bag",
    "add to basket",
    "buy now",
    "in stock",
    "in-stock",
]

_CURRENCY_SYMBOLS = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
    "CAD": "$",
    "AUD": "$",
}


def _normalize_availability(raw: Optional[str]) -> Optional[str]:
    """Map a schema.org availability value to one of our verdicts, or None."""
    if not raw:
        return None
    token = str(raw).rstrip("/").split("/")[-1].split("#")[-1].lower()
    token = re.sub(r"[^a-z]", "", token)
    return _SCHEMA_AVAILABILITY.get(token)


def _iter_nodes(data):
    """Yield every dict node from arbitrarily nested JSON-LD (@graph, arrays)."""
    if isinstance(data, list):
        for item in data:
            yield from _iter_nodes(item)
    elif isinstance(data, dict):
        yield data
        if "@graph" in data:
            yield from _iter_nodes(data["@graph"])


def _is_product(node: dict) -> bool:
    t = node.get("@type")
    if isinstance(t, list):
        return any(str(x).lower() == "product" for x in t)
    return str(t).lower() == "product"


def _format_price(price, currency: Optional[str]) -> Optional[str]:
    if price in (None, ""):
        return None
    symbol = _CURRENCY_SYMBOLS.get((currency or "").upper())
    price_str = str(price)
    if symbol:
        return f"{symbol}{price_str}"
    if currency:
        return f"{price_str} {currency}"
    return price_str


def _collect_offers(offers) -> List[dict]:
    """Flatten offers, which may be a single Offer, a list, or an AggregateOffer."""
    nodes: List[dict] = []
    if isinstance(offers, dict):
        nodes.append(offers)
        if isinstance(offers.get("offers"), list):
            nodes += [o for o in offers["offers"] if isinstance(o, dict)]
    elif isinstance(offers, list):
        nodes = [o for o in offers if isinstance(o, dict)]
    return nodes


def _offer_matches_variant(offer: dict, variant_id: str) -> bool:
    """True if this offer corresponds to the variant the user is viewing."""
    needle = f"variant={variant_id}"
    for key in ("url", "@id"):
        val = offer.get(key)
        if isinstance(val, str) and needle in val:
            return True
    return False


def _apply_offers(result: dict, offer_nodes: List[dict], variant_id: Optional[str]) -> None:
    """Set availability/price on result from the offers, respecting the selected variant.

    On a multi-variant page (e.g. Shopify), each variant is its own offer. We must use
    the offer matching the URL's ?variant=; otherwise an arbitrary first variant's stock
    status would be reported (the original false-negative bug). With no specific variant,
    the product is "buyable" if ANY variant is in stock.
    """
    if not offer_nodes:
        return

    chosen = None
    if variant_id:
        chosen = next(
            (o for o in offer_nodes if _offer_matches_variant(o, variant_id)), None
        )

    if chosen is not None:
        verdict = _normalize_availability(chosen.get("availability"))
        if verdict:
            result["availability"] = verdict
            vname = chosen.get("name")
            label = f' for variant "{vname}"' if isinstance(vname, str) and vname else ""
            result["signal"] = f"schema.org availability{label}: {chosen.get('availability')}"
        price = _format_price(chosen.get("price"), chosen.get("priceCurrency"))
        if price:
            result["price"] = price
        return

    # No matching variant: aggregate across all offers.
    verdicts = [v for v in (_normalize_availability(o.get("availability")) for o in offer_nodes) if v]
    multi = len(offer_nodes) > 1
    if verdicts:
        if IN_STOCK in verdicts:
            result["availability"] = IN_STOCK
            result["signal"] = (
                "schema.org: at least one variant in stock" if multi
                else "schema.org availability: InStock"
            )
        elif PREORDER in verdicts:
            result["availability"] = PREORDER
            result["signal"] = "schema.org availability: PreOrder"
        else:
            result["availability"] = OUT_OF_STOCK
            result["signal"] = (
                "schema.org: all variants out of stock" if multi
                else "schema.org availability: OutOfStock"
            )
    for o in offer_nodes:
        price = _format_price(o.get("price"), o.get("priceCurrency"))
        if price:
            result["price"] = price
            break


def parse_jsonld(scripts: List[str], variant_id: Optional[str] = None) -> dict:
    """Parse JSON-LD <script> contents into a partial product result.

    `variant_id` is the value of the URL's ?variant= (Shopify), used to pick the right
    offer on multi-variant pages. Returns a dict that may contain: availability, signal,
    product_name, details, price. Empty dict when no usable Product node is found.
    """
    for raw in scripts:
        if not raw or not raw.strip():
            continue
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            continue

        for node in _iter_nodes(data):
            if not isinstance(node, dict) or not _is_product(node):
                continue

            result: dict = {}
            name = node.get("name")
            if isinstance(name, str) and name.strip():
                result["product_name"] = name.strip()

            desc = node.get("description")
            if isinstance(desc, str) and desc.strip():
                result["details"] = desc.strip()

            _apply_offers(result, _collect_offers(node.get("offers")), variant_id)

            if result:
                return result
    return {}


def render_markdown(html: str) -> str:
    """Convert page HTML to clean markdown, stripping noise that pollutes heuristics."""
    if not html:
        return ""
    # markdownify strips the listed tags entirely (content removed, not just unwrapped).
    md = markdownify(
        html,
        strip=["script", "style", "nav", "footer", "header", "noscript", "svg", "form"],
    )
    # Collapse the runs of blank lines markdownify leaves behind.
    return re.sub(r"\n{3,}", "\n\n", md).strip()


def _scan_phrases(haystack: str) -> Tuple[Optional[str], Optional[str]]:
    """Return (verdict, matched_phrase) from a lowercased text blob."""
    lowered = haystack.lower()
    for phrase in _OUT_PHRASES:
        if phrase in lowered:
            return OUT_OF_STOCK, phrase
    for phrase in _IN_PHRASES:
        if phrase in lowered:
            return IN_STOCK, phrase
    return None, None


def heuristic_availability(
    button_texts: List[str], markdown: str
) -> Tuple[str, Optional[str]]:
    """Fallback verdict from interactive elements first, then cleaned markdown.

    Buttons are the strongest cue and markdownify drops button affordances, so we scan
    them directly before falling back to the prose.
    """
    button_blob = " | ".join(t for t in button_texts if t)
    verdict, phrase = _scan_phrases(button_blob)
    if verdict:
        return verdict, f'button: "{phrase}"'

    verdict, phrase = _scan_phrases(markdown)
    if verdict:
        return verdict, f'page text: "{phrase}"'

    return UNKNOWN, None


def first_paragraph(markdown: str) -> Optional[str]:
    """First meaningful prose line from markdown, for the details fallback."""
    for line in markdown.splitlines():
        stripped = line.strip()
        # Skip list bullets, headings, quotes, tables, and link/breadcrumb lines.
        if not stripped or stripped[0] in "*-#>|[!":
            continue
        if "](" in stripped:  # markdown link — usually nav/breadcrumb, not prose
            continue
        if len(stripped) >= 40:
            return stripped
    return None
