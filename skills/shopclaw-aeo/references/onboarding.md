# Onboarding

Goal: one short session with the owner, then everything else runs without them until the plan needs approval.

## Ask once (only what you can't find)

1. Store domain (and myshopify handle if they have several domains).
2. Main markets and languages; whether they sell B2B, D2C or both.
3. Which competitors they lose sales to (you will add the ones AI actually picks).
4. What access they can give: Shopify Admin, analytics, Search Console, Merchant Center.
5. Anything off-limits: products not to touch, brand voice rules, regulated claims (safety, health, kids).

Everything else comes from the site: homepage, `/collections`, `/agents.md`, `/llms.txt`, `/.well-known/ucp`, `/policies/shipping-policy`, `/policies/refund-policy`, `/pages/about*`.

## Connections (write `connections.md`)

| Source | How to reach it | Unlocks | Without it |
|---|---|---|---|
| Shopify Admin | Shopify MCP (`graphql_query`, `run-analytics-query`), or a custom-app token in an env var | full catalog audit (GTIN, category, SEO, status), read-back after writes, gated writes, ShopifyQL referrals | `--public` catalog audit; no writes |
| Analytics (Shopify or GA4) | ShopifyQL, GA4 Data API | AI referral sessions, orders, revenue; best sellers by revenue | traffic not measured |
| Search Console | Search Console API or owner export | indexing of product pages; queries in buyer words for prompts | indexing not verified |
| Merchant Center | owner screenshot or export | product disapprovals, GTIN and policy warnings Google already sees | |
| Browser tool | Claude in Chrome, built-in browser, gstack `/browse` | collecting AI answers logged out; fetching the store when the sandbox proxy blocks it | owner pastes answers |

Never print, echo or log tokens. Test env vars one at a time by name.

Record the Shopify Catalog state from the admin (Sales channels > Agentic): eligible product count, or the Ineligible reason. This is admin-only; ask the owner for a screenshot if you can't see it.

## brand.json

Fill from `templates/brand.json`. Notes:
- `competitors`: stores and brands a shopper could buy the same thing from, as AI names them. Include marketplaces (Amazon, eBay, big category retailers) only if the answers actually recommend them; add any brand recommended in 2+ answers after the first scoring run.
- `aliases`: how people write the store (with and without spaces, the domain, short names).
- `not_confused_with`: namesakes. Generic store names (two common words) collide with books, apps and shows; add distinctive terms so those mentions are not counted.
- `b2b`: Shopify excludes B2B-only products from agentic channels when it can detect them, and uses the D2C price for mixed products. A B2B-heavy store needs that checked in onboarding.
- `best_sellers`: handles. The site audit samples them first (`--handles`).

## prompts.md

Follow `references/prompts-ecommerce.md`. Show the list to the owner, take edits, then freeze it: the control loop compares runs only when prompts, engines and collection method stay the same. New prompts go into a new version (`prompts-v2.md`) with their own baseline.

## Done when

- `brand.json`, `prompts.md`, `connections.md` exist and the owner has seen the prompts.
- Assumptions are written at the top of `connections.md`.
