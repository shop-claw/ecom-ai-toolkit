# Recommendations

`findings.json` already maps each check id to a fix, owner, effort and write class (the `FIX`
table in `scripts/aeo_score.py`). This file is how to turn the top findings into work that a
human can approve in minutes.

## Ranking adjustments (say what you changed and why)

1. **Revenue first.** A fix on the 20 best sellers beats the same fix on the long tail. Re-scope catalog fixes to best sellers in phase 1.
2. **Data you already have before data you must create.** S3g (barcodes exist, theme drops them) and S8 (stale price markup) are template fixes; K1 (no barcodes) needs suppliers.
3. **Access blockers before everything.** A1, A2, A5 fail = nothing else is read.
4. **Visibility losses decide content work.** Write content for prompts the store lost, not generic "blog more".
5. **Past decisions.** In ShopClaw, check `decisions/` and `playbooks/`: never re-propose a reverted change without saying what's different.

## Fix patterns

**Stores that already generate JSON-LD elsewhere.** If product markup comes from a metafield written by a script, an SEO app or a feed tool, fix it inside that pipeline instead of adding `templates/product-jsonld.liquid` next to it. Static markup refreshed on a schedule is exactly where S8 (price/availability drift) shows up: regenerate on price and stock changes, or move offers to live Liquid. Third-party licensed products may need `brand` left out when the vendor is not the real brand.

**Product JSON-LD (S1, S2, S3, S3g, S7, S8, S9, S11).** One snippet: `templates/product-jsonld.liquid`. Remove other Product markup (theme default, review app, SEO app) first, or S9 fails. Install on an unpublished theme copy, run the site audit with `--from-dir` on its preview pages or validate 2 products in the Rich Results Test, then publish. Verify: S1, S2, S8, S9 pass on the live store.

**Organization + policies (S10, S12, S4, S5).** `templates/organization-jsonld.liquid`. The return days, fees and shipping times in it must match the policy pages word for word in meaning; read both and quote them in the change-set.

**Agent files (G1, G2).** `templates/agents.md.liquid`: factual, short, with links: what the store sells, for whom, top categories, best sellers, ship-to countries and times, return window, authenticity/warranty, contact, and the machine endpoints. No superlatives; agents quote it.

**robots (A1).** `templates/robots.txt.liquid`. Allow search and user agents; training-bot blocking is the owner's choice, stated in the change-set.

**Descriptions (C1, K5, K6, K7).** Structure for agents and humans:
1. First sentence: what it is, for whom, the main differentiator.
2. Facts as a list: size/dimensions, material, scale, compatibility, standards and certifications (only real ones), what's in the box, care.
3. Who it's not for / how to choose between variants.
4. Shipping or authenticity note only if product-specific.
Draft for 3 best sellers first, owner approves voice, then batches of 25 with prior values recorded. Map repeated facts to metafields and to Channel mapping so Shopify Catalog sends them as attributes.

**Category + GTIN (K1, K2).** Taxonomy category is a bulk, reversible write the agent can propose. GTINs: ask suppliers or use the manufacturer barcodes printed on packaging. Own-label or handmade goods: leave empty, never invent.

**Collections and FAQ (C6, C8, V_open_ground).** One collection intro per lost "best X / where to buy X" prompt: 60-150 words, what's in it, who it's for, how to choose, 3 named picks with links. FAQ answers the exact buyer questions from `prompts.md` and support, answer first.

**Off-site (V_not_in_running, V_wrong_facts).** From `gap_cited_domains`: classify each source (listicle, forum thread, video, marketplace, review site, competitor page). For each of the top 5: is the store listed, can it be (contact, submission form, affiliate program, marketplace listing), who acts. Draft outreach; the owner sends. Never post on forums as the brand without disclosure.

**B2B stores.** Check that D2C-buyable products are not caught by B2B detection (B2B catalogs, login-required, private mode). Standards and compliance language (OSHA, ANSI, NIOSH, EN) in descriptions and structured data where true; agents filter on them.

## Writing the report (`templates/report.md`)

Lead with the one sentence that matters, then the scorecard, then 5 to 12 actions, each tied to evidence (check ids, prompts, cited URLs). Bad action: "improve content quality". Good action: "Output the barcodes Shopify already has as gtin13 in product JSON-LD: 11 of 15 sampled best sellers have one, 0 output it (S3g)."
