# Checks

Every check has an id. Findings, plan tasks and the control loop all key on it, so a fix is
verified by re-running exactly the check that found the problem. Status: pass, warn, fail, info
(reported, not scored), skip (not measurable with the current inputs).

## Layer: access (can agents reach the store)

| Id | Check | Fail means | Script |
|---|---|---|---|
| A0 | Homepage reachable | audit could not load the store (often the sandbox proxy, not the store) | site |
| A1 | AI search/user agents allowed in robots.txt on /, /products/, /collections/, /pages/, /policies/ | that engine cannot fetch those pages when answering | site |
| A1b | Training crawlers blocked | info only: a business choice. Google-Extended also controls Gemini grounding | site |
| A2 | CDN/firewall serves AI user agents like a browser | Cloudflare or a bot app blocks agents even when robots allows them. Probe fakes UAs from the auditor's IP; confirm in real bot logs | site |
| P0 | Sampled product pages return 200 | a product in the sitemap or the best-seller list is unpublished, redirected or deleted | site |
| A3 | Sitemap lists products, collections, pages | unpublished or Unlisted products, broken sitemap | site |
| A4 / A4h | Product pages / homepage have 150+ words in the raw HTML | content is injected by JS apps; most AI fetchers don't run JS | site |
| A5 | Product pages indexable with a self canonical | noindex or canonical to another URL | site |

Manual: Search Console coverage for product URLs; Bing Webmaster Tools verified with sitemap (Copilot and ChatGPT search lean on Bing's index); server or Cloudflare logs for real AI bot hits per path.

## Layer: agent (agent discovery and agentic commerce)

| Id | Check | Notes |
|---|---|---|
| G1 | /agents.md or /llms.txt served | Shopify's canonical agent file is /agents.md; /llms.txt and /llms-full.txt mirror it. Customize via `agents.md.liquid` |
| G2 | Agent file carries the store's own facts | default Shopify text has no shipping, returns, audience or best sellers |
| G3 | /.well-known/ucp profile present | Universal Commerce Protocol discovery: capabilities (catalog, cart, checkout, order) and the MCP endpoint agents call. Missing usually means the store is not eligible for Shopify Catalog |

Manual (admin only): Sales channels > Agentic shows the Shopify Catalog product count or an Ineligible reason; Channel mapping shows which metafields and tag prefixes feed the catalog; ChatGPT/Copilot opt-out state. The product count does not prove what a given AI channel shows. Optional: WebMCP tools on the storefront (`document.modelContext`) for in-browser agents (see sources: ora/webmcp); not scored yet.

## Layer: schema (machine-readable product truth)

Based on Google's merchant listing requirements and the Adobe structured-data-validator rules.

| Id | Check | Detail |
|---|---|---|
| S0 | JSON-LD parses | trailing commas or unescaped quotes from a description break the whole block |
| S1 | Product (or ProductGroup) JSON-LD in server HTML on product pages | microdata-only is a warn |
| S2 | Required: name, image, offers as Offer (not AggregateOffer), numeric price, priceCurrency, availability | |
| S3 | Recommended identity: brand, description, gtin*, sku/mpn | |
| S3g | Shopify has variant barcodes but the theme does not output gtin | cheapest high-value fix: data already exists |
| S4 | shippingDetails on Offer, or store-level shipping service on Organization | |
| S5 | hasMerchantReturnPolicy on Offer or Organization | |
| S6 | aggregateRating present | info. Only from real, visible reviews |
| S7 | Multi-variant products described as ProductGroup/hasVariant or per-variant offers | |
| S8 | JSON-LD price and availability match the live variants (`/products/<handle>.js`) | stale app markup tells agents the wrong price |
| S9 | Exactly one Product entity per page | theme + review app often both output one |
| S10 | Organization/OnlineStore on homepage with name, url, logo, sameAs | |
| S11 | BreadcrumbList on product pages | |
| S12 | Store-wide return and shipping policy in Organization markup | |

Manual: run 2 best sellers through Google's Rich Results Test and the Schema Markup Validator; Merchant Center diagnostics (disapprovals, missing GTIN, policy mismatches).

## Layer: catalog (what Shopify Catalog syndicates)

Whole-catalog checks from the Admin export (`--admin`); `--public` skips K1, K2, K9.

| Id | Check | Warn / fail above |
|---|---|---|
| K0 | Catalog loaded | fail when the input has no active products (wrong file or query) |
| K1 | Variants carry GTIN barcodes | 10% / 40% missing |
| K1b | Barcodes are valid GTIN lengths | any |
| K2 | Shopify standard product category set | 5% / 25% |
| K3 | Vendor set | 2% / 10% |
| K4 | Product type set | 10% / 30% |
| K5 | Description 60+ words | 10% / 30% |
| K6 | Description states concrete facts (size, material, specs, standards, compatibility, contents) | 20% / 50% |
| K7 | Descriptions unique | 5% / 15% |
| K8 | Image alt text everywhere | 10% / 40% |
| K9 | Custom SEO title and description | 30% / 70% |
| K10 | Title is not one word or a bare code | 10% / 30% |
| K11 | Multi-variant products have named options | 2% / 10% |
| K12 | Variants carry SKUs | 10% / 40% |
| K13 | Active products are buyable (not every variant sold out); needs `availableForSale` / public `available` | 10% / 30% |

Thresholds are this skill's defaults for prioritizing, not industry benchmarks.

## Layer: content (answerable pages)

| Id | Check |
|---|---|
| C1 | Sampled product descriptions 60+ words (superseded by K5 when the catalog audit ran) |
| C2 | Meta descriptions present |
| C4 | Product images have alt text (sample) |
| C5 | Shipping and refund policies published with 80+ words of text |
| C6 | FAQ / help page linked or in the pages sitemap |
| C8 | Sampled collections have a description that says what's in them and who for |
| C9 | Languages/markets declared (hreflang), info |

Manual: is the FAQ answering real buyer questions in the first sentence; do policy pages state countries, costs, times, return window and who pays return shipping in plain text.

## Visibility (outcome, from `aeo_answers.py`)

Not a check list: rates and lost-answer reasons (`references/scoring.md`). Findings `V_open_ground`, `V_not_in_running`, `V_cited_not_picked`, `V_named_not_picked`, `V_wrong_facts`, `V_traffic`.

## Offline mode

When the sandbox can't reach the store (proxy 403, `A0` fail with an error, not a status code): fetch with the browser or web-fetch tool and save raw HTML/JSON under one folder, mapping URL paths to files: `/` -> `index.html`, `/robots.txt` -> `robots.txt`, `/sitemap.xml`, `/sitemap_products_1.xml`, `/products/<h>` -> `products/<h>.html`, `/products/<h>.js`, `/collections/<h>` -> `collections/<h>.html` and `.json`, `/policies/<p>` -> `policies/<p>.html`, `/agents.md`, `/llms.txt`, `/.well-known/ucp` -> `.well-known/ucp.html`, `/products.json?page=N` -> `products__pageN.json`. Then `--from-dir <folder>`. Save raw source (view-source / fetch), not the rendered DOM, or A4 and S1 will read too well. UA probes (A2) are skipped offline.
