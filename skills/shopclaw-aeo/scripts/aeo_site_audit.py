#!/usr/bin/env python3
"""ShopClaw AEO site audit for a Shopify storefront (read-only, public URLs only).

Usage:
  python3 aeo_site_audit.py <domain> --out aeo/site-<date>.json [--products 12] [--collections 4]
  python3 aeo_site_audit.py <domain> --from-dir saved_pages/ --out ...   # offline (see Fetcher)

Layers checked:
  access   can AI crawlers and agents reach the store (robots.txt, CDN, sitemaps, raw HTML text)
  agent    agent discovery files (agents.md, llms.txt, llms-full.txt, /.well-known/ucp, MCP)
  schema   machine-readable product truth (JSON-LD Product/Offer per Google merchant listing,
           Organization, BreadcrumbList, consistency with the live product data)
  content  answerable content (descriptions, meta, policies as text, FAQ, collection copy)

Every check has an id that the recommendation map, the plan and the control loop key on.
Exit code 0 even when checks fail: failing checks are findings, not script errors.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aeo_common import (  # noqa: E402
    AI_BOTS, BROWSER_UA, UA_PROBES, Fetcher, as_list, check, find_type, jsonld_nodes, node_types,
    now_iso, parse_html, parse_robots, robots_allows, strip_html, words, write_json,
)

AVAIL_IN = {"instock", "limitedavailability", "onlineonly", "preorder", "presale", "backorder", "madetoorder"}


# --------------------------------------------------------------------------- helpers

def loc_list(xml_text):
    try:
        root = ET.fromstring(xml_text.strip().encode("utf-8"))
    except Exception:
        return []
    # only sitemap <loc>, not <image:loc> / <video:...> (old Shopify CDN image URLs contain /products/)
    return [el.text.strip() for el in root.iter()
            if (el.tag == "loc" or el.tag.endswith("}loc")) and "sitemap-image" not in el.tag
            and "sitemap-video" not in el.tag and el.text]


def pick_spread(items, n):
    if n <= 0:
        return []
    if len(items) <= n:
        return items
    step = len(items) / n
    return [items[int(i * step)] for i in range(n)]


def num(v):
    """Parse a price: 29.99, "29.99", "1,299.00", "1.299,00", "12,50", "USD 29.99"."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"[^\d,.\-]", "", str(v or ""))
    if not re.search(r"\d", s):
        return None
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        s = s.replace("." if dec == "," else ",", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", s) else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def offer_nodes(product):
    offs = []
    for o in as_list(product.get("offers")):
        if not isinstance(o, dict):
            continue
        if "AggregateOffer" in node_types(o):
            offs.append(o)
            offs.extend(x for x in as_list(o.get("offers")) if isinstance(x, dict))
        else:
            offs.append(o)
    return offs


def offer_price(o):
    p = num(o.get("price"))
    if p is None:
        for ps in as_list(o.get("priceSpecification")):
            if isinstance(ps, dict) and not ps.get("priceType"):
                p = num(ps.get("price"))
                if p is not None:
                    break
    return p


def availability_token(o):
    a = str(o.get("availability") or "")
    return a.rstrip("/").split("/")[-1].lower()


def live_product(f, handle):
    """Shopify's public product endpoints. .js has availability and prices in cents."""
    r = f.get(f"/products/{handle}.js")
    data = r.json() if r.ok else None
    if isinstance(data, dict) and data.get("variants"):
        vs = []
        for v in data["variants"]:
            p = v.get("price")
            vs.append({
                "price": (p / 100.0) if isinstance(p, (int, float)) else num(p),
                "available": v.get("available"),
                "barcode": v.get("barcode") or None,
                "sku": v.get("sku") or None,
                "title": v.get("title"),
            })
        return {"source": ".js", "title": data.get("title"), "description_html": data.get("description") or "",
                "vendor": data.get("vendor"), "type": data.get("type"), "variants": vs,
                "options": [o.get("name") if isinstance(o, dict) else o for o in data.get("options", [])],
                "images": data.get("media") or data.get("images") or []}
    r = f.get(f"/products/{handle}.json")
    data = (r.json() or {}).get("product") if r.ok else None
    if isinstance(data, dict):
        vs = [{"price": num(v.get("price")), "available": None, "barcode": v.get("barcode") or None,
               "sku": v.get("sku") or None, "title": v.get("title")} for v in data.get("variants", [])]
        return {"source": ".json", "title": data.get("title"), "description_html": data.get("body_html") or "",
                "vendor": data.get("vendor"), "type": data.get("product_type"), "variants": vs,
                "options": [o.get("name") for o in data.get("options", []) if isinstance(o, dict)],
                "images": data.get("images") or []}
    return None


# --------------------------------------------------------------------------- layers

def audit_access(f, out, ctx):
    r = f.get("/robots.txt")
    if not r.ok:
        out.append(check("A1", "access", "robots.txt reachable", "warn", "medium",
                         [f"/robots.txt -> {r.status or r.error}"],
                         "Shopify always serves robots.txt; a failure here usually means the audit could not reach the store."))
        groups, sm = [], []
    else:
        groups, sm = parse_robots(r.text)
        ctx["robots_sitemaps"] = sm
    paths = ["/", "/products/", "/collections/", "/pages/", "/policies/"]
    blocked_search, blocked_training, notes = [], [], []
    for bot, kind in AI_BOTS.items():
        bad = [p for p in paths if not robots_allows(groups, bot, p)]
        if bad:
            (blocked_training if kind == "training" else blocked_search).append(f"{bot} ({kind}) blocked on {', '.join(bad)}")
    if r.ok:
        if blocked_search:
            out.append(check("A1", "access", "AI search and user agents allowed in robots.txt", "fail", "high",
                             blocked_search, "These agents fetch pages when they answer a shopper. Blocked = that engine cannot read or cite those pages. Fix in robots.txt.liquid."))
        else:
            out.append(check("A1", "access", "AI search and user agents allowed in robots.txt", "pass", "high",
                             [f"{len([b for b, k in AI_BOTS.items() if k != 'training'])} search/user agents allowed on {', '.join(paths)}"]))
        out.append(check("A1b", "access", "AI training crawlers (policy choice)", "info", "low",
                         blocked_training or ["no training crawler blocked"],
                         "Blocking training bots is a business choice, not an AEO error. Google-Extended is listed as grounding: blocking it can remove the store from Gemini answers."))

    # A2 CDN / firewall: compare browser vs bot user agents on the homepage
    statuses = {}
    for name, ua in UA_PROBES.items():
        rr = f.get("/", ua=ua)
        statuses[name] = rr.status if rr.status else (rr.error or "error")
    if all(isinstance(v, str) and v.startswith("offline") for k, v in statuses.items() if k != "browser"):
        out.append(check("A2", "access", "CDN/firewall lets AI user agents through", "skip", "medium",
                         ["offline mode: UA probes not run"]))
    else:
        base = statuses.get("browser")
        diff = [f"{k}: {v}" for k, v in statuses.items() if k != "browser" and v != base]
        st = "warn" if diff else "pass"
        out.append(check("A2", "access", "CDN/firewall lets AI user agents through", st, "high",
                         [f"browser: {base}"] + (diff or ["all probes match the browser response"]),
                         "Probe uses faked user agents from the auditor's IP; real bots are verified by IP. Confirm in Cloudflare/CDN bot logs before changing anything."))

    # A3 sitemaps
    rs = f.get("/sitemap.xml")
    prod_urls, coll_urls, page_urls = [], [], []
    if rs.ok:
        locs = loc_list(rs.text)
        children = [u for u in locs if "sitemap" in u.lower() and u.lower().split("?")[0].endswith(".xml")]
        if children:
            for c in children:
                path = urllib.parse.urlparse(c).path + ("?" + urllib.parse.urlparse(c).query if urllib.parse.urlparse(c).query else "")
                cr = f.get(path)
                if not cr.ok:
                    continue
                sub = loc_list(cr.text)
                if "products" in c:
                    prod_urls += [u for u in sub if "/products/" in u]
                elif "collections" in c:
                    coll_urls += [u for u in sub if "/collections/" in u]
                elif "pages" in c:
                    page_urls += [u for u in sub if "/pages/" in u]
        else:
            prod_urls = [u for u in locs if "/products/" in u]
            coll_urls = [u for u in locs if "/collections/" in u]
            page_urls = [u for u in locs if "/pages/" in u]
        out.append(check("A3", "access", "Sitemap lists products, collections and pages",
                         "pass" if prod_urls else "fail", "high",
                         [f"products: {len(prod_urls)}", f"collections: {len(coll_urls)}", f"pages: {len(page_urls)}"]))
    else:
        out.append(check("A3", "access", "Sitemap lists products, collections and pages", "fail", "high",
                         [f"/sitemap.xml -> {rs.status or rs.error}"]))
    ctx["product_urls"], ctx["collection_urls"], ctx["page_urls"] = prod_urls, coll_urls, page_urls


def audit_agent(f, out, ctx):
    found = {}
    for path in ("/agents.md", "/llms.txt", "/llms-full.txt"):
        r = f.get(path)
        found[path] = r
    present = [p for p, r in found.items() if r.ok and len(r.text.strip()) > 20]
    out.append(check("G1", "agent", "Agent discovery files served (agents.md / llms.txt / llms-full.txt)",
                     "pass" if "/agents.md" in present or "/llms.txt" in present else "fail", "medium",
                     [f"{p}: {found[p].status or found[p].error}" for p in found]))
    body = " ".join(found[p].text for p in present)
    default_markers = ["is an online store at", "powered by Shopify"]
    is_default = bool(present) and any(m.lower() in body.lower() for m in default_markers)
    has_facts = bool(re.search(r"(?i)(ship|return|refund|warrant|guarantee|deliver)", body))
    has_fill = "FILL" in body  # unfilled placeholders from templates/agents.md.liquid
    if present:
        ev = ["looks like Shopify's auto-generated file" if is_default else "customized content detected",
              "mentions shipping/returns" if has_facts else "no shipping/returns facts found"]
        if has_fill:
            ev.append("published with FILL placeholders from the template")
        out.append(check("G2", "agent", "Agent files carry the store's own facts (who it serves, shipping, returns, best sellers)",
                         "warn" if (is_default or not has_facts or has_fill) else "pass", "medium", ev,
                         "Customize with agents.md.liquid / llms.txt.liquid: what the store sells, who for, ship-to countries, return window, top categories with links."))
    ucp = f.get("/.well-known/ucp")
    data = ucp.json() if ucp.ok else None
    if isinstance(data, dict):
        caps = []
        u = data.get("ucp") or data
        for c in as_list(u.get("capabilities")):
            if isinstance(c, dict):
                caps.append(c.get("name") or c.get("id") or "?")
            elif isinstance(c, str):
                caps.append(c)
        if isinstance(u.get("capabilities"), dict):
            caps = list(u["capabilities"].keys())
        svc = u.get("services")
        svcs = list(svc.keys()) if isinstance(svc, dict) else [str(s)[:60] for s in as_list(svc)]
        out.append(check("G3", "agent", "UCP discovery profile (/.well-known/ucp)", "pass", "medium",
                         [f"capabilities: {', '.join(caps[:12]) or 'none listed'}", f"services: {', '.join(svcs[:6]) or 'none listed'}"],
                         "Agents (Shopify Catalog, Claude for Commerce, Gemini) use this to search the catalog, build carts and hand off checkout."))
        ctx["ucp"] = {"capabilities": caps, "services": svcs}
    else:
        out.append(check("G3", "agent", "UCP discovery profile (/.well-known/ucp)", "warn", "medium",
                         [f"/.well-known/ucp -> {ucp.status or ucp.error}"],
                         "Shopify serves this for eligible stores. If missing, check Sales channels > Agentic in the admin for eligibility."))


def audit_product(f, url, out_items, ctx):
    path = urllib.parse.urlparse(url).path
    handle = path.rstrip("/").split("/")[-1]
    r = f.get(path)
    item = {"url": url, "handle": handle, "status": r.status, "issues": [], "facts": {}}
    if not r.ok:
        item["issues"].append(("P0", "fail", f"page returned {r.status or r.error}"))
        out_items.append(item)
        return
    pg = parse_html(r.text)
    nodes, errs = jsonld_nodes(pg.jsonld_raw)
    for e in errs:
        item["issues"].append(("S0", "fail", e))
    products = find_type(nodes, "Product") + find_type(nodes, "ProductGroup")
    item["facts"]["jsonld_types"] = sorted({t for n in nodes for t in node_types(n)})
    item["facts"]["microdata_product"] = pg.has_microdata_product
    live = live_product(f, handle)
    item["facts"]["live_source"] = live["source"] if live else None
    text_words = words(pg.text)
    item["facts"]["raw_text_words"] = text_words
    if text_words < 150:
        item["issues"].append(("A4", "warn", f"only {text_words} words of text in the raw HTML; agents that don't run JavaScript see a near-empty page"))

    # head / indexability
    robots_meta = pg.meta.get("robots", "")
    if "noindex" in robots_meta.lower():
        item["issues"].append(("A5", "fail", f"meta robots = {robots_meta}"))
    can = pg.canonical()
    if not can:
        item["issues"].append(("A5", "warn", "no canonical link"))
    elif urllib.parse.urlparse(can).path.rstrip("/") != path.rstrip("/"):
        item["issues"].append(("A5", "warn", f"canonical points elsewhere: {can}"))
    md = pg.meta.get("description", "")
    if not md.strip():
        item["issues"].append(("C2", "warn", "no meta description"))

    if not products:
        sev = "warn" if pg.has_microdata_product else "fail"
        item["issues"].append(("S1", sev, "no Product JSON-LD in the server-rendered HTML" + (" (microdata only)" if pg.has_microdata_product else "")))
    if len(find_type(nodes, "Product")) > 1 and not find_type(nodes, "ProductGroup"):
        names = {str(p.get("name"))[:40] for p in find_type(nodes, "Product")}
        item["issues"].append(("S9", "warn", f"{len(find_type(nodes, 'Product'))} separate Product blocks (theme + app?) names: {', '.join(names)}"))

    prod = None
    if products:
        group = find_type(nodes, "ProductGroup")
        prod = group[0] if group else products[0]
        variants_ld = [v for v in as_list(prod.get("hasVariant")) if isinstance(v, dict)] if group else []
        offer_src = variants_ld or [prod]
        offers = [o for p in offer_src for o in offer_nodes(p)]
        # S2 required
        missing = []
        if not prod.get("name"):
            missing.append("name")
        if not prod.get("image") and not any(v.get("image") for v in variants_ld):
            missing.append("image")
        if not offers:
            missing.append("offers")
        else:
            if any("AggregateOffer" in node_types(o) for o in as_list(prod.get("offers")) if isinstance(o, dict)):
                item["issues"].append(("S2", "warn", "uses AggregateOffer; Google merchant listings need Offer"))
            if not any(offer_price(o) is not None for o in offers):
                missing.append("offers.price")
            if not any(o.get("priceCurrency") or any(isinstance(ps, dict) and ps.get("priceCurrency") for ps in as_list(o.get("priceSpecification"))) for o in offers):
                missing.append("offers.priceCurrency")
            if not any(o.get("availability") for o in offers):
                missing.append("offers.availability")
        if missing:
            item["issues"].append(("S2", "fail", "missing required: " + ", ".join(missing)))
        # S3 recommended identity fields
        gtin_fields = ["gtin", "gtin8", "gtin12", "gtin13", "gtin14", "isbn"]
        has_gtin = any(prod.get(g) for g in gtin_fields) or any(o.get(g) for o in offers for g in gtin_fields) \
            or any(v.get(g) for v in variants_ld for g in gtin_fields)
        has_brand = bool(prod.get("brand"))
        has_desc = bool(str(prod.get("description") or "").strip())
        has_sku = bool(prod.get("sku") or prod.get("mpn") or any(o.get("sku") for o in offers) or any(v.get("sku") for v in variants_ld))
        rec_missing = [n for n, ok in (("brand", has_brand), ("description", has_desc), ("gtin", has_gtin), ("sku/mpn", has_sku)) if not ok]
        if rec_missing:
            item["issues"].append(("S3", "warn", "missing recommended: " + ", ".join(rec_missing)))
        live_barcodes = [v["barcode"] for v in (live or {}).get("variants", []) if v.get("barcode")]
        if live_barcodes and not has_gtin:
            item["issues"].append(("S3g", "fail", f"Shopify has barcodes ({live_barcodes[0]}...) but the theme does not output gtin"))
        item["facts"]["gtin_in_shopify"] = bool(live_barcodes)
        # S4/S5 shipping + returns (product or org level)
        org = ctx.get("org_policy", {})
        has_ship = any(o.get("shippingDetails") for o in offers) or org.get("shipping")
        has_ret = any(o.get("hasMerchantReturnPolicy") for o in offers) or org.get("returns")
        if not has_ship:
            item["issues"].append(("S4", "warn", "no shippingDetails on Offer and no shipping policy on Organization"))
        if not has_ret:
            item["issues"].append(("S5", "warn", "no hasMerchantReturnPolicy on Offer and none on Organization"))
        # S6 ratings
        item["facts"]["aggregateRating"] = bool(prod.get("aggregateRating"))
        # S7 variants
        live_vs = (live or {}).get("variants", [])
        if len(live_vs) > 1 and not variants_ld and len(offers) < 2:
            item["issues"].append(("S7", "warn", f"{len(live_vs)} variants in Shopify, JSON-LD describes one offer (no ProductGroup/hasVariant or per-variant offers)"))
        # S8 consistency with live data
        if live_vs:
            live_prices = {round(v["price"], 2) for v in live_vs if v.get("price") is not None}
            ld_prices = {round(p, 2) for p in (offer_price(o) for o in offers) if p is not None}
            stray = sorted(p for p in ld_prices if p not in live_prices)
            if ld_prices and stray:
                item["issues"].append(("S8", "fail", f"JSON-LD price {stray} not among live variant prices {sorted(live_prices)[:6]}"))
            avail_known = [v["available"] for v in live_vs if v.get("available") is not None]
            ld_av = [availability_token(o) for o in offers if o.get("availability")]
            if avail_known and ld_av:
                any_live = any(avail_known)
                any_ld = any(a in AVAIL_IN for a in ld_av)
                if any_live != any_ld:
                    item["issues"].append(("S8", "fail", f"availability mismatch: live in-stock={any_live}, JSON-LD says {sorted(set(ld_av))}"))
        # S11 breadcrumbs
        if not find_type(nodes, "BreadcrumbList"):
            item["issues"].append(("S11", "warn", "no BreadcrumbList JSON-LD"))

    # content (from live data when available)
    if live:
        dw = words(strip_html(live.get("description_html", "")))
        item["facts"]["description_words"] = dw
        if dw < 60:
            item["issues"].append(("C1", "warn" if dw else "fail", f"product description has {dw} words"))
        imgs = live.get("images") or []
        alts = [i.get("alt") for i in imgs if isinstance(i, dict)]
        if alts and sum(1 for a in alts if a and a.strip()) < len(alts):
            item["issues"].append(("C4", "warn", f"{sum(1 for a in alts if not (a or '').strip())} of {len(alts)} product images have no alt text"))
        item["facts"]["variants"] = len(live.get("variants", []))
        item["facts"]["vendor"] = live.get("vendor")
    out_items.append(item)


def audit_home_and_org(f, out, ctx):
    r = f.get("/")
    if not r.ok:
        out.append(check("A0", "access", "Homepage reachable", "fail", "high", [f"/ -> {r.status or r.error}"],
                         "If this is a sandbox/proxy block, rerun with --from-dir using pages saved by the browser tool."))
        return False
    pg = parse_html(r.text)
    nodes, errs = jsonld_nodes(pg.jsonld_raw)
    orgs = find_type(nodes, "Organization") + find_type(nodes, "OnlineStore") + find_type(nodes, "Store")
    ev = []
    st = "fail"
    if orgs:
        o = orgs[0]
        have = [k for k in ("name", "url", "logo", "sameAs", "contactPoint", "description") if o.get(k)]
        miss = [k for k in ("name", "url", "logo", "sameAs") if not o.get(k)]
        st = "pass" if not miss else "warn"
        ev = [f"types: {', '.join(node_types(o))}", f"has: {', '.join(have)}"] + ([f"missing: {', '.join(miss)}"] if miss else [])
        ctx["org_policy"] = {"returns": bool(o.get("hasMerchantReturnPolicy")),
                             "shipping": bool(o.get("hasShippingService") or o.get("shippingDetails"))}
    else:
        ev = ["no Organization/OnlineStore JSON-LD on the homepage"]
    out.append(check("S10", "schema", "Organization JSON-LD (name, url, logo, sameAs)", st, "medium", ev + errs,
                     "Ties the store to its social profiles and marketplaces so engines know it is one entity."))
    pol = ctx.get("org_policy", {})
    out.append(check("S12", "schema", "Store-wide return and shipping policy in structured data",
                     "pass" if pol.get("returns") and pol.get("shipping") else "warn", "medium",
                     [f"Organization.hasMerchantReturnPolicy: {bool(pol.get('returns'))}",
                      f"Organization.hasShippingService: {bool(pol.get('shipping'))}"],
                     "One store-level policy covers every product; product-level only to override."))
    words_home = words(pg.text)
    out.append(check("A4h", "access", "Homepage has readable text without JavaScript",
                     "pass" if words_home >= 150 else "warn", "medium", [f"{words_home} words in raw HTML"]))
    ctx["home_links"] = pg.anchors
    ctx["home_lang"] = pg.lang
    ctx["hreflang"] = pg.hreflangs()
    return True


def audit_content(f, out, ctx):
    pol_paths = {"shipping": "/policies/shipping-policy", "refund": "/policies/refund-policy",
                 "privacy": "/policies/privacy-policy", "terms": "/policies/terms-of-service"}
    ev, bad = [], []
    for name, p in pol_paths.items():
        r = f.get(p)
        w = words(parse_html(r.text).text) if r.ok else 0
        ev.append(f"{p}: {r.status or r.error} ({w} words)")
        if name in ("shipping", "refund") and (not r.ok or w < 80):
            bad.append(name)
    ev = [e for e in ev if any(e.startswith(pol_paths[b]) for b in bad)] + [e for e in ev if not any(e.startswith(pol_paths[b]) for b in bad)]
    out.append(check("C5", "content", "Shipping and refund policies published as readable text",
                     "fail" if bad else "pass", "high", ev,
                     "Agents answer 'do they ship to X / can I return it' from these pages. Missing = the engine guesses or picks a store that says it."))
    links = [h for h in ctx.get("home_links", []) if h]
    faq = [h for h in links if re.search(r"(?i)faq|frequently|help|preguntas", h)]
    page_faq = [u for u in ctx.get("page_urls", []) if re.search(r"(?i)faq|frequently|help|preguntas", u)]
    out.append(check("C6", "content", "FAQ / help content that answers buyer questions",
                     "pass" if (faq or page_faq) else "warn", "medium",
                     (faq[:3] + page_faq[:3]) or ["no FAQ/help link on the homepage or in the pages sitemap"]))
    # collections
    colls = pick_spread([u for u in ctx.get("collection_urls", []) if not u.rstrip("/").endswith("/all")], ctx["n_collections"])
    thin = []
    for u in colls:
        p = urllib.parse.urlparse(u).path
        r = f.get(p)
        if not r.ok:
            thin.append(f"{p}: {r.status or r.error}")
            continue
        pg = parse_html(r.text)
        cj = f.get(p + ".json")
        desc_words = 0
        if cj.ok and isinstance(cj.json(), dict):
            desc_words = words(strip_html((cj.json().get("collection") or {}).get("body_html") or ""))
        else:
            desc_words = -1
        if desc_words == 0 or (desc_words < 0 and not pg.meta.get("description")):
            thin.append(f"{p}: no collection description")
        elif 0 < desc_words < 40:
            thin.append(f"{p}: {desc_words}-word description")
    if colls:
        out.append(check("C8", "content", "Collections explain what they hold and who it is for",
                         "warn" if thin else "pass", "medium", thin or [f"{len(colls)} sampled collections have descriptions"],
                         "Category pages are what engines cite for 'best X' and 'where to buy X' questions."))
    hl = ctx.get("hreflang") or []
    out.append(check("C9", "content", "Languages/markets declared (hreflang)", "info", "low",
                     [f"html lang={ctx.get('home_lang')}", f"hreflang alternates: {len(hl)}"] + [f"{a}: {b}" for a, b in hl[:5]]))


def summarize_products(items, out):
    """Collapse per-product issues into one check per id, with the share of products affected."""
    n = len(items)
    if not n:
        out.append(check("S1", "schema", "Product JSON-LD on product pages", "skip", "high", ["no product pages sampled"]))
        return
    meta = {
        "P0": ("access", "Product pages load (200)", "high"),
        "A4": ("access", "Product pages have readable text without JavaScript", "medium"),
        "A5": ("access", "Product pages indexable with a self canonical", "high"),
        "S0": ("schema", "JSON-LD parses cleanly", "high"),
        "S1": ("schema", "Product JSON-LD on product pages", "high"),
        "S2": ("schema", "Google merchant-listing required fields (name, image, Offer price/currency/availability)", "high"),
        "S3": ("schema", "Identity fields (brand, description, GTIN, SKU/MPN)", "medium"),
        "S3g": ("schema", "GTINs stored in Shopify are output in JSON-LD", "high"),
        "S4": ("schema", "Shipping details in structured data", "medium"),
        "S5": ("schema", "Return policy in structured data", "medium"),
        "S7": ("schema", "Variants described (ProductGroup / per-variant offers)", "medium"),
        "S8": ("schema", "JSON-LD price and availability match the live store", "high"),
        "S9": ("schema", "One Product entity per page (no duplicate theme/app blocks)", "medium"),
        "S11": ("schema", "BreadcrumbList on product pages", "low"),
        "C1": ("content", "Product descriptions carry enough facts (60+ words)", "high"),
        "C2": ("content", "Meta descriptions present", "low"),
        "C4": ("content", "Product images have alt text", "low"),
    }
    for cid, (layer, title, sev) in meta.items():
        hits = [(it["handle"], s, msg) for it in items for (i, s, msg) in it["issues"] if i == cid]
        handles = sorted({h for h, _, _ in hits})
        if not hits:
            if cid in ("P0", "S1", "S2", "S8", "S3", "C1", "A5"):
                out.append(check(cid, layer, title, "pass", sev, [f"0 of {n} sampled products affected"], scope={"affected": 0, "sampled": n}))
            continue
        status = "fail" if any(s == "fail" for _, s, _ in hits) else "warn"
        share = len(handles) / n
        if status == "warn" and share < 0.2 and sev != "high":
            status = "info"
        ev = [f"{len(handles)} of {n} sampled products"] + [f"{h}: {m}" for h, _, m in hits[:6]]
        out.append(check(cid, layer, title, status, sev, ev, scope={"affected": len(handles), "sampled": n, "handles": handles}))
    rated = sum(1 for it in items if it["facts"].get("aggregateRating"))
    out.append(check("S6", "schema", "Review ratings in structured data (only from real reviews)", "info", "low",
                     [f"{rated} of {n} sampled products carry aggregateRating"],
                     "Never add ratings that are not shown on the page from a real review source."))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain")
    ap.add_argument("--out", required=True)
    ap.add_argument("--products", type=int, default=12)
    ap.add_argument("--collections", type=int, default=4)
    ap.add_argument("--from-dir", default=None)
    ap.add_argument("--handles", default="", help="comma-separated product handles to audit first (best sellers)")
    ap.add_argument("--delay", type=float, default=0.4)
    a = ap.parse_args()

    f = Fetcher(a.domain, from_dir=a.from_dir, delay=a.delay)
    out, ctx = [], {"n_collections": a.collections}
    reachable = audit_home_and_org(f, out, ctx)
    if not reachable:
        report = {"domain": f.host, "generated_at": now_iso(), "mode": "offline" if a.from_dir else "live",
                  "reachable": False, "checks": out, "products": []}
        write_json(a.out, report)
        print(f"Homepage not reachable ({out[0]['evidence'][0]}). Wrote {a.out}. See references/checks.md > Offline mode.")
        return 0
    audit_access(f, out, ctx)
    audit_agent(f, out, ctx)
    urls = ctx.get("product_urls", [])
    first = [f.url(f"/products/{h.strip()}") for h in a.handles.split(",") if h.strip()]
    sample = first + [u for u in pick_spread(urls, max(0, a.products - len(first))) if u not in first]
    items = []
    for u in sample[: a.products]:
        audit_product(f, u, items, ctx)
    summarize_products(items, out)
    audit_content(f, out, ctx)

    order = {"fail": 0, "warn": 1, "info": 2, "pass": 3, "skip": 4}
    out.sort(key=lambda c: (order[c["status"]], {"high": 0, "medium": 1, "low": 2}[c["severity"]], c["id"]))
    report = {
        "domain": f.host, "generated_at": now_iso(), "mode": "offline" if a.from_dir else "live", "reachable": True,
        "sampled": {"products": len(items), "product_urls_in_sitemap": len(urls),
                    "collections_in_sitemap": len(ctx.get("collection_urls", [])), "pages_in_sitemap": len(ctx.get("page_urls", []))},
        "ucp": ctx.get("ucp"),
        "checks": out,
        "products": [{k: v for k, v in it.items()} for it in items],
    }
    write_json(a.out, report)
    counts = {s: sum(1 for c in out if c["status"] == s) for s in order}
    print(f"{f.host}: {counts['fail']} fail, {counts['warn']} warn, {counts['pass']} pass, {counts['info']} info "
          f"({len(items)} products sampled of {len(urls)}). Wrote {a.out}")
    for c in out:
        if c["status"] in ("fail", "warn"):
            print(f"  [{c['status'].upper():4}] {c['id']:4} {c['title']} :: {c['evidence'][0] if c['evidence'] else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
