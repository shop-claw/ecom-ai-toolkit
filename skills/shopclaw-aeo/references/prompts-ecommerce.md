# Building buyer prompts for an ecommerce store

Use this when onboarding a store (not SaaS). Goal: 20-30 prompts that sound like a real shopper or buyer typing into ChatGPT, Perplexity, Gemini / Google AI Mode, Copilot or Claude. The scorer runs each prompt on each engine and checks whether the store is named, recommended or cited.

## 1. File format (the scorer parses this exactly)

One prompt per line, inside `stores/<slug>/prompts.md`:

`- [p01] {type=best; words=buyer; stage=consider} best espresso grinder under $500`

- id: `p` plus two digits, unique in the file. Do not renumber after a run (history is keyed on id).
- `type`: best | where_to_buy | gift | vs | alternatives | price | problem | spec_fit | trust | branded
- `words`: category (generic product noun) | buyer (the shopper's own situation or phrasing) | brand (names a maker or brand, not the store)
- `stage`: explore | consider | decide
- Any non-bullet line (headings, notes) is ignored by the scorer. Keep notes there, never after the prompt text.

## 2. Prompt types

| type | What the buyer wants | Example (coffee equipment, D2C) | Example (workwear, B2B and D2C) |
|---|---|---|---|
| best | a ranked pick | best espresso grinder under $500 | best waterproof work boots for winter construction |
| where_to_buy | a seller | where to buy specialty coffee beans online in Spain | where to buy hi-vis jackets in bulk |
| gift | an idea for someone else | gift for a coffee lover under $50 | (rare in B2B, skip if unnatural) |
| vs | a comparison | burr vs blade grinder for pour over | steel toe vs composite toe boots |
| alternatives | a swap for a known seller | stores like <known coffee retailer> | <known industrial supplier> alternatives for workwear |
| price | cost or budget | how much does a good home espresso setup cost | price range for certified safety boots |
| problem | the buyer describes the job, not the product | why does my espresso taste sour | what do I need to keep a crew warm on a winter site |
| spec_fit | which X fits Y | which grinder works for both espresso and filter | which boot size if I wear thick socks |
| trust | is the seller legit, shipping, returns | is it safe to buy coffee machines from small online shops | which workwear suppliers ship to Alaska |
| branded | names the store (see section 6) | is <store> legit | <store> vs <competitor> |

Mix for 22-25 discovery prompts (guide, adjust to the catalog): best 3-4, where_to_buy 3-4, problem 3-4, spec_fit 2-3, vs 2, alternatives 2, price 2, gift 2 (consumer only), trust 2. At least 8 should be words=buyer, at most 5 words=brand.

## 3. Product-level vs store-level

Shopping answers often name products (with links or cards to a seller) rather than stores, and store-level prompts ("best shop for X") tend to go to stores with third-party mentions. Treat this as a working assumption and check it in your own answers. So:
- Roughly 60 percent of discovery prompts ask for a product, a spec or a solution (problem, spec_fit, vs, price). The store is cited as the place that sells the named product.
- Roughly 40 percent ask for a seller (best, where_to_buy, alternatives, trust).
- For each top category and each best seller, ask at least one product-level prompt that a store PDP could answer.

## 4. Shopping-mode prompts (product cards)

ChatGPT shopping and Google AI Mode show product cards when the prompt has purchase intent plus a concrete product, constraint or budget. Include 3-5 prompts shaped like:
- "<specific product type> under $<budget>" (price)
- "best <product> for <use>, in stock, ships to <country>" (best, decide)
- "<brand + model> buy" (where_to_buy, words=brand)
Record whether a product card appears and whether the store's product is in it. Cards depend on feed and structured data (price, availability, GTIN/MPN); a miss here is a feed task, not a content task.

## 5. Markets and languages

- Read the brand.json `markets` and `languages`. Do not assume a market from a language menu: confirm shipping, currency and demand (Search Console country report, orders by country). Anything unconfirmed is marked TODO verify in brand.json `assumptions`.
- For each confirmed non-English market, add 2-4 prompts written in the shopper's language and idiom (Spanish for ES: "donde comprar ...", "envio a Espana"), not translations of the English ones. Keep the country in the prompt when the shopper would say it.
- Do not mix languages inside one prompt unless real buyers do.
- Currency, units and standards follow the market (USD and OSHA in the US; EUR and CE in the EU).

## 6. Rules

1. Discovery prompts never name the store (or its domain). They may name competitors only in `alternatives` and `vs` prompts.
2. Exactly 5 branded prompts, in a separate "Branded" section with their own ids (continue numbering after discovery). They test name recognition, trust and collision with same-name entities. Report branded results separately from discovery, never blended.
3. Real buyer wording only (section 8). No marketing phrases ("premium curated experience"), no keyword stuffing.
4. One intent per prompt. If a prompt needs "and", split it.
5. No invented facts in prompts (no made-up models, prices, standards). Name only products, standards and brands you verified exist.
6. Keep prompts stable across runs so scores stay comparable. If the store already tracks queries, keep them verbatim, tag them, and add new ones under new ids.
7. Show the full list to the owner and get a yes before collecting any answers. Collection costs engine credits and the list defines the baseline.

## 7. B2B buyer prompts (when brand.json `b2b` is true)

Procurement and compliance buyers ask differently:
- Compliance standard first: OSHA (29 CFR), ANSI (for example fall protection and eye protection standards), NIOSH approval for respirators, NFPA/ASTM for flame-resistant clothing, CSA/ISEA where relevant. Verify each standard exists and applies before using it in a prompt.
- Job first: "what do I need to ..." (problem), "which X for Y" (spec_fit).
- Procurement mechanics: bulk and multi-site orders, purchase orders, net terms, quotes, tax exemption, W-9, government or military discounts, calibration and service, documentation (SDS, certificates).
- Supplier risk: authorized distributor of brand X, genuine product, warranty, who services it.
- Replace-the-incumbent: "<big distributor> alternatives" for specialists.
Mark which prompts a buyer would run for a single purchase vs a company account in the notes.

## 8. Sourcing real buyer words

Pull 40-60 raw phrases, then cluster into the 20-30 prompts. Order of trust:
1. Site search terms (Shopify search report, GA4 site search).
2. Search Console queries (long, question-like, and non-brand ones; note country).
3. Support tickets, chat, email and phone-call notes ("do you ship to ...", "does this fit ...").
4. Review text and returns reasons (how buyers describe the job and the disappointment).
5. Reddit and forum threads in the niche (exact titles are gold).
6. Amazon and marketplace Q&A and "customers also ask" on competitor PDPs.
7. Google People Also Ask and autocomplete.
8. Sales calls and quote requests (B2B).
Record the source of each cluster in the store's prompts.md notes. If no source is available, say so (TODO verify) rather than inventing demand.

## 9. Checklist before showing the owner

- 20-30 discovery prompts plus 5 branded, every line matches the format.
- All types covered, words and stage spread (explore, consider, decide each at least 5).
- Each confirmed market has native-language prompts.
- Product-level prompts exist for the top categories and best sellers.
- No discovery prompt names the store. Branded prompts are in their own section.
- Legacy tracked queries kept verbatim and tagged.
- Unverified assumptions listed in brand.json `assumptions` with TODO verify.
