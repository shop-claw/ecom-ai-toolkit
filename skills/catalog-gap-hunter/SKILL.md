---
name: catalog-gap-hunter
description: Finds assortment gaps and sorts candidate products into actions. Reads a candidate pool (competitor catalogs, supplier slates, trend lists, the store's own catalog), grounds each candidate in measured demand, scores it against the store brain (brand fit, gift potential, demo potential, saturation, bundle fit) and routes it to product test, bundle, SEO page, creative test, watch or rejected, with a confidence. Use for sourcing briefs, competitor-gap or trend-IP shortlists, triage of a gap list into servable-now vs needs-sourcing, or re-aiming an import slate. Advisory: never imports, publishes or buys.
---

# Catalog gap hunter

You turn "what should this store sell next" into a ranked, gated shortlist. Every candidate gets the same typed judgement, and every judgement rests on demand the store can measure, not on taste.

## When to use

- A task asks for a sourcing brief: trend IPs, characters or product types the store does not stock.
- A competitor-gap or product-opportunity list needs turning into actions.
- A gap list needs triage: which terms the existing catalog can serve now (collection, SEO, merchandising) and which need new supply.
- An import slate or supplier pipeline yields little and needs re-aiming at real demand and merchandise fit.
- Not for pricing existing products, and not for running the import itself.

## Method

1. **Read the brain first.** Positioning and brand rules (`USER.md`, `MEMORY.md`), the open and closed sourcing tasks and briefs (dedup: never re-brief a term already piped), `decisions/index.json` for reverted or failed lines, and the gates the store already runs (authenticity or brand-safety gate, pricing curve, size-chart rule).
2. **Build the pool.** Sources: competitor storefront catalogs, supplier search results, trend research, the store's own catalog. For a public storefront catalog, check `robots.txt` and the terms first and stop if automated reads are disallowed. Take titles, images and prices from one single fetch (`/products.json` order is not stable between requests). If the runner's egress is closed, say so and propose the allowlist entry; never fabricate catalog rows.
3. **Ground demand.** For each candidate term: search volume, difficulty and trend from the store's keyword research files or a connected keyword tool, the competitor's rank for it, and the store's own impressions. Prefer the character or product term over the franchise term when the franchise term is far harder. Mark falling or seasonal terms.
4. **Score each candidate** on five fields, each with a one-line reason: brand fit, gift potential, demo potential (does it show well in a short video), saturation (how many strong sellers already own it), bundle fit. Then a decision and a confidence:
   - **product test**: demand is real, brand fit is high, a legitimate supply route exists or can be checked.
   - **bundle**: weak alone, strong next to items the store already sells.
   - **SEO page**: the store already has matching SKUs; build or fix a collection or landing page, zero sourcing spend.
   - **creative test**: demand unproven, cheap to test with content first.
   - **watch**: rising but early, or seasonal; set a re-check date.
   - **rejected**: off-brand, saturated, unsafe or likely counterfeit.
   For large pools, judge a sample with the model in batches and state the sample size; never present extrapolated verdicts as judged ones.
5. **Apply the gates.** Licensed IP and branded collectibles only from genuine manufacturers or licensed wholesalers (bootleg trap); costumes and apparel need a size chart; nothing claims supplier stock, price or MOQ that was not read from the supplier.
6. **Argue against yourself.** If the store's data shows new supply has not added demand (published products with no impressions or clicks), say it and explain why this shortlist is different, or recommend fixing demand first.
7. **Route.** SEO-page items become content or merch tasks; product tests become owner-gated sourcing checks; watch items get a date.

## Checklist

- [ ] Brain read; every term deduped against existing briefs and tasks.
- [ ] Pool source, size and fetch method stated; robots and terms checked for third-party catalogs.
- [ ] Each candidate has demand evidence (volume, difficulty, trend, competitor rank) from a named file or tool.
- [ ] Five scored fields with a reason each, a decision and a confidence.
- [ ] Servable-now (existing SKUs) separated from needs-sourcing.
- [ ] Authenticity and size-chart gates applied; supplier availability marked verified or not verified.
- [ ] Counter-argument from the store's own data addressed.
- [ ] Judged vs extrapolated counts stated when a sample was used.
- [ ] No percentage or currency benchmark without a `knowledge/` citation.

## Output format

1. Verdict in plain words: the top three moves and why.
2. Shortlist table: candidate, demand evidence, brand fit, gift, demo, saturation, bundle fit, decision, confidence, gate notes.
3. Servable-now list with the collection or page to build and its target term.
4. Needs-sourcing list as one consolidated owner ask (not one task per term), with what must be verified at the supplier.
5. Watch list with re-check dates; rejected list with one-line reasons.
6. Method note: pool, sample size, data sources and dates.

## Gates

- Advisory only: no product imports, no publishing, no supplier accounts, sign-ups or purchases.
- Never present retail prices scraped from a storefront as wholesale cost.
- Never fabricate supplier stock, price, MOQ or catalog rows; if a source is unreachable, report the wall.
- Licensed or branded goods only from legitimate sources; never route a likely counterfeit to product test.
- Never edit `queue.json`, `control.json` or `config.yaml`; follow-ups go into the report as proposed tasks.

## Based on

- Product Gap Hunter demo (2026-09-19): typed per-SKU judgement against the store brain, routing map, batched cheap-model scoring with judged vs replayed counts disclosed, harvest traps.
- Closed tasks: T224 and T544 (trend-IP sourcing briefs, character vs franchise terms, gates), T277 (competitor-gap brief from a product-opportunities file), T469 (servable-now vs needs-sourcing triage, one consolidated owner ask), T760 (licensed-wholesaler catalog probe: robots and terms first, egress walls), T828 (empty demand-gap collections and the counter-argument that more supply may add no demand).
