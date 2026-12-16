# eCom AI Toolkit by ShopClaw

The free public starting point for [ShopClaw by ECORN](https://getshopclaw.com/), an AI operations workflow for Shopify stores.

Practical, copy-able guides for running a Shopify business with Claude Code or Codex: memory, ad and email connectors, store connection, seasonal prep. The skills now live in [shop-claw/skills](https://github.com/shop-claw/skills).

| # | Guide | What you get |
|---|---|---|
| 1 | [Build a Store Brain](guides/01-store-brain.md) | A git-based memory for one store, the loop, the write gate |
| 2a | [Google Ads connector](guides/02a-google-ads-connector.md) | Official read server plus a safe write layer (stage, then confirm) |
| 2b | [Meta Ads connector](guides/02b-meta-ads-connector.md) | Official Meta Ads MCP, a DIY server, and a browser fallback |
| 3 | [Shopify connector](guides/03-shopify-connector.md) | How a Shopify store is wired to an AI operator, interactive and headless |
| 3b | [Klaviyo connector](guides/03b-klaviyo-connector.md) | Official Klaviyo MCP: remote and local setup, scopes, safe-send guardrails |
| 4 | [BFCM 2026 prep + prompts](guides/04-bfcm-2026-prep.md) | Data-driven plan from Shopify, Meta, Google Ads and Klaviyo data: pull, reconcile, strategy, staging, live monitoring |
| 5 | [CRO audit skill by ECORN](https://github.com/shop-claw/skills/blob/main/ecorn-cro-audit/SKILL.md) | A full Shopify CRO audit procedure with GA4 and Clarity, as a Claude skill |
| 6 | [ShopClaw AEO skill](https://github.com/shop-claw/skills/tree/main/shopclaw-aeo) | Get recommended by AI shopping agents: onboarding, agent-readiness and AI-answer audits, ranked fixes, a 90-day plan and verified implementation, for Claude and Codex |

## Agentique skills

The skills moved to **[shop-claw/skills](https://github.com/shop-claw/skills)**. The `skills/` folder here keeps only stubs that point there, so old links still lead somewhere.

| Skill | What it does |
|---|---|
| [shopclaw-aeo](https://github.com/shop-claw/skills/blob/main/shopclaw-aeo/SKILL.md) | How AI shopping agents and answer engines see, recommend and cite your store, with fixes and a 90-day plan |
| [shopify-margin-audit](https://github.com/shop-claw/skills/blob/main/shopify-margin-audit/SKILL.md) | Variants priced below your target gross margin |
| [figma-to-shopify-visual-qa](https://github.com/shop-claw/skills/blob/main/figma-to-shopify-visual-qa/SKILL.md) | Compare a Shopify preview with its approved design at the same viewport |
| [low-stock-watchlist](https://github.com/shop-claw/skills/blob/main/low-stock-watchlist/SKILL.md) | Variants out of stock or close to your reorder threshold |
| [post-purchase-upsell-audit](https://github.com/shop-claw/skills/blob/main/post-purchase-upsell-audit/SKILL.md) | Which orders saw a post-purchase offer and why others missed it |
| [shopify-theme-regression-tests](https://github.com/shop-claw/skills/blob/main/shopify-theme-regression-tests/SKILL.md) | Turn a theme change into a repeatable Playwright test |
| [shopify-markets-price-check](https://github.com/shop-claw/skills/blob/main/shopify-markets-price-check/SKILL.md) | Catch market price discrepancies before a price update |
| [b2b-buyer-journey-audit](https://github.com/shop-claw/skills/blob/main/b2b-buyer-journey-audit/SKILL.md) | Walk one wholesale buying task from lookup to quote or reorder |
| [search-opportunity-audit](https://github.com/shop-claw/skills/blob/main/search-opportunity-audit/SKILL.md) | Choose the next pages to improve from Search Console data (based on OpenSEO, MIT) |
| [ecorn-impact-report](https://github.com/shop-claw/skills/blob/main/ecorn-impact-report/SKILL.md) | Measure what a shipped CRO or speed plan actually changed |
| [retention-audit](https://github.com/shop-claw/skills/blob/main/retention-audit/SKILL.md) | Read-only Klaviyo audit against 11 checks, with ranked fixes |
| [catalog-gap-hunter](https://github.com/shop-claw/skills/blob/main/catalog-gap-hunter/SKILL.md) | Rank what your store should sell next |

## Using the skills

Install and usage notes for each skill, including the CRO audit and AEO skills, are in [shop-claw/skills](https://github.com/shop-claw/skills).

## Principles behind all of it

- Read first, write later. Every connector starts read-only.
- Preview, then confirm. Nothing that spends money or changes a live store happens without a human yes.
- Measure every change, and read the value back.
- Secrets never go in git or in chat.

## Related projects

- [shop-claw/google-ads-powerful-mcp](https://github.com/shop-claw/google-ads-powerful-mcp): a reference implementation of the Google Ads write layer from guide 2a (stage, preview, confirm).

## Contributing

Corrections and field notes are welcome. If an API or a menu path has changed, open an issue with the date and what you saw.

Licensed under MIT. Built by [ECORN](https://ecorn.agency).
