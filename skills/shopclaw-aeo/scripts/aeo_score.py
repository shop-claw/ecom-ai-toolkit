#!/usr/bin/env python3
"""ShopClaw AEO scorecard + ranked findings.

  python3 aeo_score.py <aeo_dir> [--site FILE] [--catalog FILE] [--visibility FILE] [--traffic FILE]

Defaults pick the newest site-*.json / catalog-*.json in <aeo_dir> and visibility.json.
Writes <aeo_dir>/scorecard.json and <aeo_dir>/findings.json.

Two separate numbers, never blended:
  Readiness (0-100)  can agents reach, read and trust the store's data. Inputs we control.
  Visibility         do engines actually name / recommend / cite the store. The outcome.
Readiness going up is no promise visibility follows; the control loop measures both.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aeo_common import now_iso, read_json, write_json  # noqa: E402

LAYER_WEIGHTS = {"access": 20, "agent": 10, "schema": 25, "catalog": 25, "content": 20}
SEV_W = {"high": 3, "medium": 2, "low": 1}
STATUS_CREDIT = {"pass": 1.0, "warn": 0.5, "fail": 0.0}
EFFORT_DIV = {"S": 1, "M": 2, "L": 3}

# Recommendation library keyed by check id. owner: agent (ShopClaw/Claude can do it, gated),
# dev (theme/code), owner (merchant decision or account access), offsite (outreach, listings).
# write: what kind of change it is, which decides the approval gate.
FIX = {
    "P0": ("Fix product pages that don't load", "Check the listed handles: unpublished, redirected or deleted products still in the sitemap or best-seller list.", "S", "owner", "config"),
    "K0": ("Load the catalog", "The export had no active products: check the query, the status filter and that the file is the product export.", "S", "agent", "none"),
    "A0": ("Make the storefront reachable for the audit", "Rerun live, or save pages with the browser tool and rerun with --from-dir.", "S", "agent", "none"),
    "A1": ("Unblock AI search/user agents in robots.txt.liquid", "Remove Disallow rules for OAI-SearchBot, ChatGPT-User, PerplexityBot, Perplexity-User, Claude-SearchBot, Claude-User, Googlebot, Bingbot on /products, /collections, /pages, /policies. Keep training-bot choices as they are.", "S", "dev", "theme"),
    "A2": ("Check CDN/bot-protection rules for AI agents", "In Cloudflare (or the app doing bot protection) allow verified AI search bots; confirm with real bot logs, not the probe alone.", "M", "owner", "config"),
    "A3": ("Fix sitemap coverage", "Check that products are published to the Online Store channel and not Unlisted; resubmit sitemap in Search Console and Bing Webmaster Tools.", "S", "owner", "config"),
    "A4": ("Render product content in the server HTML", "Move description, price, variant and spec blocks out of JS-only app widgets into Liquid sections.", "M", "dev", "theme"),
    "A4h": ("Put readable text on the homepage", "Add a short server-rendered intro: what the store sells, for whom, where it ships.", "S", "agent", "content"),
    "A5": ("Fix noindex / canonical on product pages", "Remove noindex from product templates; canonical must be the product's own URL.", "S", "dev", "theme"),
    "G1": ("Serve agents.md / llms.txt", "Shopify serves defaults for eligible stores; if absent add agents.md.liquid and llms.txt.liquid templates (templates/agents.md.liquid).", "S", "agent", "theme"),
    "G2": ("Customize agents.md with the store's own facts", "Fill templates/agents.md.liquid: what you sell, who for, top categories with links, ship-to countries and times, return window, warranty, contact. Keep it factual and short.", "S", "agent", "theme"),
    "G3": ("Check Shopify Catalog / agentic eligibility", "Admin > Sales channels > Agentic: read the product count or the Ineligible reason; review product data mapping.", "S", "owner", "config"),
    "S0": ("Fix invalid JSON-LD", "Repair the template that outputs broken JSON (often trailing commas or unescaped quotes in descriptions: use | json filter).", "S", "dev", "theme"),
    "S1": ("Output Product JSON-LD on every product page", "Use templates/product-jsonld.liquid (server-rendered, one Product/ProductGroup per page).", "M", "dev", "theme"),
    "S2": ("Complete Google merchant-listing required fields", "Offer (not AggregateOffer) with numeric price, priceCurrency and schema.org availability per variant.", "S", "dev", "theme"),
    "S3": ("Add brand, description, GTIN, SKU/MPN to Product JSON-LD", "Map vendor -> brand.name, variant.barcode -> gtin, variant.sku -> sku.", "S", "dev", "theme"),
    "S3g": ("Output the GTINs Shopify already has", "Barcodes exist in Shopify but the theme drops them: add gtin from variant.barcode in the JSON-LD snippet.", "S", "dev", "theme"),
    "S4": ("Add shipping details to structured data", "Organization-level hasShippingService or Offer.shippingDetails with rate, destination, handling and transit time matching the shipping policy.", "M", "dev", "theme"),
    "S5": ("Add return policy to structured data", "Organization.hasMerchantReturnPolicy (applicableCountry, returnPolicyCategory, merchantReturnDays, returnFees, returnMethod) matching the refund policy page.", "S", "dev", "theme"),
    "S7": ("Describe variants (ProductGroup + hasVariant)", "One ProductGroup with variesBy and a Product per variant (own price, availability, gtin, url with ?variant=).", "M", "dev", "theme"),
    "S8": ("Make JSON-LD price/availability match the live store", "Generate offers from the live variant objects in Liquid (no cached app markup); remove stale duplicate blocks.", "S", "dev", "theme"),
    "S9": ("Remove duplicate Product markup", "Keep one source (theme or one app); disable the other's JSON-LD output.", "S", "dev", "theme"),
    "S10": ("Complete Organization JSON-LD", "name, url, logo, sameAs (Instagram, TikTok, YouTube, Amazon/marketplace pages, Trustpilot), contactPoint.", "S", "dev", "theme"),
    "S11": ("Add BreadcrumbList", "Home > Collection > Product in JSON-LD.", "S", "dev", "theme"),
    "S12": ("Store-wide return + shipping policy markup", "One Organization-level MerchantReturnPolicy and ShippingService covers every product.", "S", "dev", "theme"),
    "C1": ("Rewrite thin product descriptions", "Fact-first copy: what it is, who it's for, key specs as a list, what's included, care/compatibility. Agent drafts, owner approves, reversible write.", "M", "agent", "store-reversible"),
    "C2": ("Fill meta descriptions", "Unique, factual, ~150 chars, include the product type and the main reason to buy.", "S", "agent", "store-reversible"),
    "C4": ("Add image alt text", "Describe the product and variant in the image; no keyword stuffing.", "S", "agent", "store-reversible"),
    "C5": ("Publish shipping and refund policies as text", "Settings > Policies. Include countries, costs, times, return window, who pays return shipping, exceptions.", "S", "owner", "store-reversible"),
    "C6": ("Add an FAQ page with real buyer questions", "Answer the questions from prompts.md and support tickets in the first sentence of each answer; link to products. FAQPage markup only if the page is truly Q&A.", "M", "agent", "content"),
    "C8": ("Write collection descriptions that answer 'best X for Y'", "60-150 words: what's in it, who it's for, how to choose, top picks with links. Agent drafts, owner approves.", "M", "agent", "store-reversible"),
    "K1": ("Backfill GTINs (UPC/EAN) on variants", "Get codes from suppliers/manufacturers; mark custom goods as no-GTIN. Never invent codes.", "L", "owner", "store-reversible"),
    "K1b": ("Fix malformed barcodes", "Barcodes must be 8, 12, 13 or 14 digits.", "S", "agent", "store-reversible"),
    "K2": ("Set Shopify standard product category", "Bulk-assign the taxonomy category (and its category attributes) so agents can filter by size, material, color.", "M", "agent", "store-reversible"),
    "K3": ("Set vendor to the real brand", "Vendor = manufacturer brand for resold goods, store brand for own-label.", "S", "agent", "store-reversible"),
    "K4": ("Set product type", "Consistent product types that match how shoppers name the thing.", "S", "agent", "store-reversible"),
    "K5": ("Expand thin descriptions", "Same as C1, prioritized by revenue (best sellers first).", "M", "agent", "store-reversible"),
    "K6": ("Add concrete facts to descriptions", "Specs list (size, material, capacity, standards/certifications, compatibility, what's in the box). Map key specs to metafields and Channel mapping.", "M", "agent", "store-reversible"),
    "K7": ("De-duplicate copied descriptions", "Each product needs at least its own first paragraph and its own spec list.", "M", "agent", "store-reversible"),
    "K8": ("Fill missing alt text across the catalog", "Bulk write, reversible.", "S", "agent", "store-reversible"),
    "K9": ("Fill SEO titles and meta descriptions", "Bulk write, reversible; best sellers first.", "S", "agent", "store-reversible"),
    "K10": ("Rewrite weak titles", "Brand + product type + key attribute (size/model/material). Titles feed every agent listing.", "M", "agent", "store-reversible"),
    "K11": ("Name variant options", "Size, Color, Material... instead of Title/Option1.", "S", "agent", "store-reversible"),
    "K13": ("Stop syndicating sold-out products to AI channels, or label them honestly", "Owner decision: set long-term sold-out products to Unlisted or exclude them from the agentic channels; keep preorder/backorder only where it's real. Re-check after the next restock cycle.", "S", "owner", "config"),
    "K12": ("Add SKUs", "Needed for MPN/SKU matching and support.", "S", "owner", "store-reversible"),
    # visibility-derived
    "V_open_ground": ("Own the questions nobody wins yet", "Write the clearest answer page (buying guide / collection intro / FAQ) for each open-ground prompt, with the store's products as the picks.", "M", "agent", "content"),
    "V_not_in_running": ("Get onto the sources engines cite for your category", "Work the gap_cited_domains list: listicles, Reddit/forum threads, YouTube reviews, marketplaces, comparison sites. Draft outreach; owner sends.", "L", "offsite", "offsite"),
    "V_cited_not_picked": ("Fix the store pages engines cite but don't pick", "Add who-it's-for, price, shipping/returns, proof (reviews, certifications) and a comparison to the cited pages.", "M", "agent", "content"),
    "V_named_not_picked": ("Answer the objection engines give", "Read the reason in each answer (price, range, trust, shipping) and fix it on-site and in third-party profiles.", "M", "owner", "content"),
    "V_wrong_facts": ("Correct wrong facts at their source", "For each wrong claim, fix or request correction on the cited page; publish the right fact on-site in plain text.", "M", "offsite", "offsite"),
    "V_traffic": ("Measure AI referrals", "GA4/Shopify: segment sessions from chatgpt.com, perplexity.ai, gemini.google.com, copilot.microsoft.com, claude.ai; add 'AI assistant' to post-purchase survey.", "S", "agent", "config"),
}


def newest(d, pattern):
    files = sorted(glob.glob(os.path.join(d, pattern)))
    return files[-1] if files else None


def layer_scores(checks):
    acc = {}
    for c in checks:
        if c["status"] not in STATUS_CREDIT:
            continue
        w = SEV_W[c["severity"]]
        got, tot = acc.get(c["layer"], (0.0, 0.0))
        acc[c["layer"]] = (got + w * STATUS_CREDIT[c["status"]], tot + w)
    return {k: round(100 * g / t) for k, (g, t) in acc.items() if t}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--site")
    ap.add_argument("--catalog")
    ap.add_argument("--visibility")
    ap.add_argument("--traffic", help="JSON {period, ai_sessions, total_sessions, ai_orders, ai_revenue, by_source{}}")
    ap.add_argument("--out-prefix", default="")
    a = ap.parse_args()
    d = a.dir
    # dated outputs only: catalog-export.json (the raw Admin export) lives in the same folder
    site = read_json(a.site or newest(d, "site-[0-9]*.json"), {}) or {}
    cat = read_json(a.catalog or newest(d, "catalog-[0-9]*.json"), {}) or {}
    vis = read_json(a.visibility or os.path.join(d, "visibility.json"), {}) or {}
    traffic = read_json(a.traffic or os.path.join(d, "traffic.json"), {}) or {}

    checks = (site.get("checks") or []) + (cat.get("checks") or [])
    layers = layer_scores(checks)
    present = {k: w for k, w in LAYER_WEIGHTS.items() if k in layers}
    readiness = round(sum(layers[k] * w for k, w in present.items()) / sum(present.values())) if present else None

    findings = []
    for c in checks:
        if c["status"] not in ("fail", "warn"):
            continue
        fx = FIX.get(c["id"], (c["title"], "", "M", "agent", "content"))
        prio = SEV_W[c["severity"]] * (1.0 if c["status"] == "fail" else 0.5) * LAYER_WEIGHTS.get(c["layer"], 10) / EFFORT_DIV[fx[2]]
        findings.append({"id": c["id"], "layer": c["layer"], "status": c["status"], "severity": c["severity"],
                         "check": c["title"], "evidence": c["evidence"][:6], "scope": c.get("scope"),
                         "fix": fx[0], "how": fx[1], "effort": fx[2], "owner": fx[3], "write": fx[4],
                         "priority": round(prio, 1), "verify": {"check_id": c["id"], "expect": "pass"}})

    vm = (vis.get("metrics") or {}).get("discovery")
    reasons = vis.get("reasons") or {}
    total_lost = sum(v for k, v in reasons.items() if k != "won")
    for r, n in reasons.items():
        if r == "won" or not n:
            continue
        fx = FIX["V_" + r]
        share = n / total_lost if total_lost else 0
        ev = [f"{n} lost answers labeled {r}"]
        if r == "not_in_running":
            ev += [f"cited in gap answers: {dm} x{k}" for dm, k in (vis.get("gap_cited_domains") or [])[:6]]
        if r == "open_ground":
            ev += [f"{x['engine']}/{x['id']}: {x['prompt']}" for x in (vis.get("up_for_grabs") or [])[:5]]
        findings.append({"id": "V_" + r, "layer": "visibility", "status": "fail", "severity": "high",
                         "check": f"Lost AI answers: {r.replace('_', ' ')}", "evidence": ev, "scope": {"answers": n},
                         "fix": fx[0], "how": fx[1], "effort": fx[2], "owner": fx[3], "write": fx[4],
                         "priority": round(40 + 40 * share / EFFORT_DIV[fx[2]], 1),
                         "verify": {"metric": "visibility.recommend_rate", "expect": "up", "rerun_after_days": 21}})
    if not traffic:
        fx = FIX["V_traffic"]
        findings.append({"id": "V_traffic", "layer": "visibility", "status": "warn", "severity": "medium",
                         "check": "AI referral traffic measured", "evidence": ["no traffic.json yet"], "scope": None,
                         "fix": fx[0], "how": fx[1], "effort": fx[2], "owner": fx[3], "write": fx[4], "priority": 6.0,
                         "verify": {"file": "traffic.json", "expect": "exists"}})
    # prior work (ShopClaw brain or the owner): don't re-propose what is done, queued or lost before
    prior = {x["id"]: x for x in ((read_json(os.path.join(d, "prior.json"), {}) or {}).get("items") or [])}
    for f in findings:
        p = prior.get(f["id"])
        if not p:
            continue
        f["prior"] = p
        st = p.get("state")
        if st in ("reverted", "no_effect"):
            f["priority"] = round(f["priority"] * 0.3, 1)
            f["how"] = f"Tried before ({p.get('ref')}: {st}). Only retry with a different approach. " + f["how"]
        elif st in ("shipped", "in_queue", "recurring"):
            f["how"] = f"Existing work {p.get('ref')} ({st}) covers this: fix or extend it, don't add a parallel one. " + f["how"]

    # a catalog-wide check supersedes the same problem seen on the product sample
    ids = {f["id"] for f in findings}
    for sample_id, catalog_id in (("C1", "K5"), ("C4", "K8"), ("C2", "K9")):
        if sample_id in ids and catalog_id in ids:
            findings = [f for f in findings if f["id"] != sample_id]
    findings.sort(key=lambda f: -f["priority"])
    for i, f in enumerate(findings, 1):
        f["rank"] = i

    scorecard = {
        "generated_at": now_iso(), "domain": site.get("domain") or vis.get("domain"),
        "inputs": {"site": site.get("generated_at"), "catalog": cat.get("generated_at"),
                   "visibility": vis.get("generated_at"), "traffic": traffic.get("period")},
        "readiness": {"score": readiness, "layers": layers, "weights": LAYER_WEIGHTS,
                      "missing_layers": [k for k in LAYER_WEIGHTS if k not in layers]},
        "visibility": None if not vm else {
            "engines": vis.get("engines"), "answers": vm["answers"], "mention_rate": vm["mention_rate"],
            "recommend_rate": vm["recommend_rate"], "citation_rate": vm["citation_rate"],
            "first_place": vm["first_place"], "share_of_voice": vm["share_of_voice"],
            "needs_reading": vis.get("needs_reading"), "reasons": reasons,
            "by_engine": {k: {"mention_rate": v["mention_rate"], "recommend_rate": v["recommend_rate"]}
                          for k, v in (vis.get("metrics", {}).get("by_engine") or {}).items()}},
        "traffic": traffic or None,
        "counts": {s: sum(1 for c in checks if c["status"] == s) for s in ("fail", "warn", "pass", "info", "skip")},
    }
    pre = a.out_prefix
    write_json(os.path.join(d, f"{pre}scorecard.json"), scorecard)
    write_json(os.path.join(d, f"{pre}findings.json"), {"generated_at": now_iso(), "findings": findings})
    print(f"Readiness {readiness}/100  layers {layers}")
    if vm:
        print(f"Visibility: mentioned {vm['mention_rate']}, recommended {vm['recommend_rate']}, cited {vm['citation_rate']} over {vm['answers']} answers")
    for f in findings[:12]:
        print(f"  #{f['rank']:<2} [{f['owner']:7}] {f['id']:16} {f['fix']}  (prio {f['priority']}, effort {f['effort']})")
    print(f"Wrote {pre}scorecard.json and {pre}findings.json in {d}")


if __name__ == "__main__":
    main()
