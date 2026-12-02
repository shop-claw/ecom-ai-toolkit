#!/usr/bin/env python3
"""ShopClaw AEO catalog audit: is the product data agents receive complete and specific?

Shopify Catalog syndicates title, description, options, images, price and availability to AI
channels; GTINs, taxonomy category and mapped metafields decide how well a product matches a
shopper's question. This script scores the whole catalog, not a sample.

Inputs (pick one):
  --admin products.json|.jsonl   Admin GraphQL export (query in references/shopify-graphql.md).
                                 Gives barcodes, taxonomy category, SEO fields, status. Preferred.
  --public <domain>              Public /products.json (no barcodes/category/SEO; still useful).
  --public <domain> --from-dir D Offline copy of the public pages (products__page1.json ...).

  python3 aeo_catalog_audit.py --admin aeo/catalog-export.json --out aeo/catalog-<date>.json
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aeo_common import Fetcher, check, now_iso, strip_html, words, write_json  # noqa: E402

SPEC_RX = re.compile(
    r"(?i)(\b\d+(\.\d+)?\s?(cm|mm|m|in|inch|inches|\"|kg|g|lb|lbs|oz|ml|l|w|v|mah)\b|material|dimension|"
    r"size|weight|capacity|compatib|certif|ansi|en ?\d{3}|osha|nfpa|iso ?\d{3,5}|warranty|includes|"
    r"in the box|made of|made from|scale|tama[ñn]o|material)"
)
GTIN_RX = re.compile(r"^\d{8}$|^\d{12,14}$")


def norm_admin(raw):
    """Accept GraphQL edges/nodes, a flat list, {'products': [...]}, or bulk-operation JSONL rows."""
    if isinstance(raw, dict):
        raw = raw.get("products") or raw.get("data", {}).get("products") or raw
        if isinstance(raw, dict) and "edges" in raw:
            raw = [e["node"] for e in raw["edges"]]
        elif isinstance(raw, dict) and "nodes" in raw:
            raw = raw["nodes"]
    out = []
    for p in raw or []:
        def nodes(v):
            if isinstance(v, dict):
                if "edges" in v:
                    return [e["node"] for e in v["edges"]]
                if "nodes" in v:
                    return v["nodes"]
            return v or []
        variants = nodes(p.get("variants"))
        media = nodes(p.get("media")) or nodes(p.get("images"))
        alts = []
        for m in media:
            a = m.get("alt")
            if a is None and isinstance(m.get("image"), dict):
                a = m["image"].get("altText")
            if a is None:
                a = m.get("altText")
            alts.append(a or "")
        cat = p.get("category")
        out.append({
            "id": p.get("id"), "handle": p.get("handle"), "title": p.get("title") or "",
            "status": (p.get("status") or "").upper() or None,
            "vendor": p.get("vendor") or "", "type": p.get("productType") or "",
            "category": (cat or {}).get("fullName") if isinstance(cat, dict) else (cat or None),
            "description_html": p.get("descriptionHtml") or p.get("body_html") or "",
            "seo_title": (p.get("seo") or {}).get("title"), "seo_description": (p.get("seo") or {}).get("description"),
            "tags": p.get("tags") or [], "published": bool(p.get("onlineStoreUrl")) if "onlineStoreUrl" in p else None,
            "options": [o.get("name") for o in (p.get("options") or []) if isinstance(o, dict)],
            "variants": [{"sku": v.get("sku"), "barcode": v.get("barcode"), "price": v.get("price"),
                          "title": v.get("title"), "available": v.get("availableForSale")} for v in variants],
            "image_alts": alts,
            "metafields": len(nodes(p.get("metafields"))) if p.get("metafields") is not None else None,
            "source": "admin",
        })
    return out


def load_jsonl(path):
    parents, children = {}, collections.defaultdict(list)
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if "__parentId" in row:
                children[row["__parentId"]].append(row)
            else:
                parents[row["id"]] = row
    for pid, p in parents.items():
        vs = [c for c in children[pid] if "ProductVariant" in str(c.get("id", ""))]
        ms = [c for c in children[pid] if "Media" in str(c.get("id", "")) or "Image" in str(c.get("id", "")) or "alt" in c]
        mf = [c for c in children[pid] if "Metafield" in str(c.get("id", ""))]
        p["variants"] = vs
        p["media"] = ms
        if mf:
            p["metafields"] = mf
    return list(parents.values())


def load_public(domain, from_dir, max_pages):
    f = Fetcher(domain, from_dir=from_dir)
    out = []
    for page in range(1, max_pages + 1):
        r = f.get(f"/products.json?limit=250&page={page}")
        data = r.json() if r.ok else None
        prods = (data or {}).get("products") or []
        if not prods:
            if page == 1 and not r.ok:
                print(f"public /products.json -> {r.status or r.error}", file=sys.stderr)
            break
        for p in prods:
            out.append({
                "id": p.get("id"), "handle": p.get("handle"), "title": p.get("title") or "", "status": None,
                "vendor": p.get("vendor") or "", "type": p.get("product_type") or "", "category": None,
                "description_html": p.get("body_html") or "", "seo_title": None, "seo_description": None,
                "tags": p.get("tags") or [], "published": True,
                "options": [o.get("name") for o in p.get("options", []) if isinstance(o, dict)],
                "variants": [{"sku": v.get("sku"), "barcode": v.get("barcode"), "price": v.get("price"),
                              "title": v.get("title"), "available": v.get("available")} for v in p.get("variants", [])],
                "image_alts": [i.get("alt") or "" for i in p.get("images", [])],
                "metafields": None, "source": "public",
            })
        if len(prods) < 250:
            break
    return out


def pct(n, d):
    return round(100.0 * n / d, 1) if d else 0.0


def audit(products, store_brand=None):
    live = [p for p in products if p["status"] in (None, "ACTIVE")]
    n = len(live)
    res, worst = [], collections.defaultdict(list)
    if not n:
        return [check("K0", "catalog", "Catalog loaded", "fail", "high", ["no active products in input"])], {}, []
    admin = any(p["source"] == "admin" for p in live)

    def add(cid, title, bad, sev, thresholds=(10, 30), detail="", known=True):
        """bad: list of handles failing. thresholds: % above which warn / fail."""
        if not known:
            res.append(check(cid, "catalog", title, "skip", sev, ["needs the Admin export (--admin)"], detail))
            return
        share = pct(len(bad), n)
        st = "pass" if share <= thresholds[0] else ("warn" if share <= thresholds[1] else "fail")
        ev = [f"{len(bad)} of {n} active products ({share}%)"] + [f"e.g. {h}" for h in bad[:5]]
        res.append(check(cid, "catalog", title, st, sev, ev, detail, scope={"affected": len(bad), "total": n, "pct": share}))
        for h in bad:
            worst[h].append(cid)

    # K1 GTIN coverage (variant barcodes)
    no_gtin, bad_gtin = [], []
    for p in live:
        bcs = [str(v.get("barcode") or "").strip() for v in p["variants"]]
        if not any(bcs):
            no_gtin.append(p["handle"])
        elif any(b and not GTIN_RX.match(b) for b in bcs):
            bad_gtin.append(p["handle"])
    add("K1", "Variants carry GTIN barcodes (UPC/EAN)", no_gtin, "high", (10, 40),
        "GTINs let agents and Google match the product to the same item elsewhere (reviews, price comparisons). Custom/handmade goods may legitimately have none: mark them, don't invent codes.",
        known=admin)
    if admin and bad_gtin:
        add("K1b", "Barcodes look like valid GTIN-8/12/13/14", bad_gtin, "medium", (0, 5))
    # K2 taxonomy category
    add("K2", "Shopify standard product category set", [p["handle"] for p in live if not p["category"]], "high", (5, 25),
        "The category drives which category attributes agents can filter on (size, material, color...).", known=admin)
    # K3 vendor/brand
    add("K3", "Vendor (brand) set",
        [p["handle"] for p in live if not p["vendor"].strip()], "medium", (2, 10))
    # K4 product type
    add("K4", "Product type set", [p["handle"] for p in live if not p["type"].strip()], "low", (10, 30))
    # K5 description depth + facts
    thin, nofacts = [], []
    for p in live:
        text = strip_html(p["description_html"])
        if words(text) < 60:
            thin.append(p["handle"])
        if not SPEC_RX.search(text):
            nofacts.append(p["handle"])
    add("K5", "Descriptions have 60+ words", thin, "high", (10, 30),
        "Agents answer from the description. Short copy = nothing to quote for 'which X is best for Y'.")
    add("K6", "Descriptions state concrete facts (size, material, specs, compatibility, what's included)", nofacts, "high", (20, 50))
    # K7 duplicates
    hashes = collections.defaultdict(list)
    for p in live:
        t = strip_html(p["description_html"]).lower()
        if words(t) >= 15:
            hashes[hashlib.md5(t.encode()).hexdigest()].append(p["handle"])
    dups = [h for hs in hashes.values() if len(hs) > 1 for h in hs]
    add("K7", "Descriptions are unique", dups, "medium", (5, 15))
    # K8 alt text
    add("K8", "Every product image has alt text",
        [p["handle"] for p in live if p["image_alts"] and any(not (a or "").strip() for a in p["image_alts"])], "low", (10, 40))
    # K9 SEO fields
    add("K9", "Custom SEO title and meta description",
        [p["handle"] for p in live if not (p["seo_title"] and p["seo_description"])], "low", (30, 70), known=admin)
    # K10 titles
    weak = []
    for p in live:
        t = p["title"].strip()
        if len(t.split()) < 2 or (t.isupper() and len(t) > 6) or (re.search(r"\b[A-Z]{2,}-?\d{3,}\b", t) and len(t.split()) < 4):
            weak.append(p["handle"])
    add("K10", "Titles say what the product is (not one word or a bare code)", weak, "medium", (10, 30))
    # K11 variant options named
    unnamed = [p["handle"] for p in live if len(p["variants"]) > 1 and (not p["options"] or any(o in ("Title", "Option1", "Default") for o in p["options"]))]
    add("K11", "Multi-variant products have named options (Size, Color...)", unnamed, "medium", (2, 10))
    # K12 SKU
    add("K12", "Variants carry SKUs", [p["handle"] for p in live if not any((v.get("sku") or "").strip() for v in p["variants"])], "low", (10, 40))

    # K13 sellable: active products where every variant is unavailable still reach agentic channels
    known = [p for p in live if p["variants"] and all(v.get("available") is not None for v in p["variants"])]
    if known:
        dead = [p["handle"] for p in known if not any(v["available"] for v in p["variants"])]
        share = pct(len(dead), len(known))
        st = "pass" if share <= 10 else ("warn" if share <= 30 else "fail")
        res.append(check("K13", "catalog", "Active products are actually buyable (not all variants sold out)", st, "high",
                         [f"{len(dead)} of {len(known)} active products have no available variant ({share}%)"] + [f"e.g. {h}" for h in dead[:5]],
                         "Shopify Catalog sends active products to ChatGPT, Copilot, Gemini and Meta. Sold-out products waste agent recommendations and erode trust. Decide: hide (Unlisted / exclude from channel) or mark preorder/backorder honestly.",
                         scope={"affected": len(dead), "total": len(known), "pct": share}))
    else:
        res.append(check("K13", "catalog", "Active products are actually buyable (not all variants sold out)", "skip", "high",
                         ["export has no variant availability (add availableForSale to the query)"]))

    summary = {
        "active_products": n,
        "all_products": len(products),
        "source": "admin" if admin else "public",
        "draft_or_archived": sum(1 for p in products if p["status"] in ("DRAFT", "ARCHIVED")),
        "unlisted": sum(1 for p in products if p["status"] == "UNLISTED"),
        "vendors_top": collections.Counter(p["vendor"] for p in live).most_common(8),
        "types_top": collections.Counter(p["type"] for p in live).most_common(8),
        "categories_top": collections.Counter((p["category"] or "(none)").split(" > ")[0] for p in live).most_common(8) if admin else None,
    }
    if store_brand:
        own = sum(1 for p in live if p["vendor"].strip().lower() == store_brand.lower())
        summary["vendor_equals_store_name"] = own
    worst_list = sorted(worst.items(), key=lambda kv: -len(kv[1]))[:40]
    return res, summary, [{"handle": h, "failed": c} for h, c in worst_list]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--admin")
    ap.add_argument("--public")
    ap.add_argument("--from-dir")
    ap.add_argument("--max-pages", type=int, default=20)
    ap.add_argument("--brand", help="store's own brand name (flags vendor == store name)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.admin:
        if a.admin.endswith(".jsonl"):
            products = norm_admin(load_jsonl(a.admin))
        else:
            with open(a.admin, encoding="utf-8") as fh:
                products = norm_admin(json.load(fh))
    elif a.public:
        products = load_public(a.public, a.from_dir, a.max_pages)
    else:
        ap.error("give --admin or --public")
    checks, summary, worst = audit(products, a.brand)
    write_json(a.out, {"generated_at": now_iso(), "summary": summary, "checks": checks, "worst_products": worst})
    print(f"catalog: {summary.get('active_products', 0)} active products ({summary.get('source')}). Wrote {a.out}")
    for c in checks:
        if c["status"] in ("fail", "warn", "skip"):
            print(f"  [{c['status'].upper():4}] {c['id']:4} {c['title']} :: {c['evidence'][0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
