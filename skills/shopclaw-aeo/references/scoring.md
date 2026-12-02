# Scoring

## Two numbers, never blended

**Readiness (0-100)** from `aeo_score.py`: can agents reach, read and trust the store's data. Per layer, each scored check counts by severity (high 3, medium 2, low 1); pass earns full credit, warn half, fail none; info and skip don't count. Layer weights: access 20, agent 10, schema 25, catalog 25, content 20. Missing layers are left out and listed in `missing_layers`, so a public-only audit is not comparable with an Admin one: compare like with like.

**Visibility** from `aeo_answers.py`: what engines actually answered. Discovery prompts only (branded prompts are for accuracy).

| Metric | Meaning |
|---|---|
| mention_rate | answers that name the store / answers collected |
| recommend_rate | answers that present the store as a good pick / answers read |
| citation_rate | answers linking to the store's own domain |
| first_place | answers where the store is the first recommendation |
| share_of_voice | the store's recommendations / all recommendations of tracked brands |

Split by engine, prompt type, words (category vs buyer), stage. Always print "one sample per prompt" (or "3 samples" for the buying-stage prompts) next to the numbers. Empty or failed collections are excluded, not counted as absence.

## Reading answers (fill `recommended`)

- Recommended = presented as a good choice for this shopper. Listed with a caveat, "also exists", or "avoid" is a mention, not a recommendation.
- In ecommerce, answers often recommend **products** (with store links or shopping cards) rather than stores. Count the store as recommended when it is named or linked as a place to buy a recommended product. Note product-level wins in `note`.
- Marketplaces count as brands when the answer sends the shopper there ("buy it on Amazon"). If Amazon or another marketplace wins 2+ answers, add it to `competitors` and rerun.
- "It depends" answers with picks per situation: every pick counts, in order.
- Shopping cards (ChatGPT, Google AI Mode): paste the card's store names and prices into the answer file; they count like text.
- Branded prompts: check facts, not ranking. Wrong price, wrong shipping countries, wrong return window, "counterfeit" or "not legit" claims go to `accuracy.md` with the cited URL, and the matching discovery answers get `reason_override: "wrong_facts"`.

## Why each answer was lost (automatic once `recommended` is filled)

| Reason | Answer shows | Usual fix |
|---|---|---|
| open_ground | recommends nobody | publish the clearest answer: collection intro, buying guide, FAQ |
| not_in_running | doesn't name or cite the store | get onto the cited sources (lists, Reddit, YouTube, marketplaces), build the page type it cites |
| cited_not_picked | cites the store's page, picks others | fix that page: who it's for, price, shipping, returns, proof, comparison |
| named_not_picked | names the store, picks others | answer the stated reason (price, range, trust, shipping) on-site and off-site |
| wrong_facts | describes the store wrongly | fix the source page it cites, state the fact in plain text on-site |

## Searched vs from memory

Answers with links searched the web: pages, lists and feeds move them within weeks. Answers without links came from model memory: they move slowly, through how consistently the store is described across the web. Report which kind dominates per engine.

## Honesty rules

- Compare runs only when prompts, engines, market, login state and collection method match.
- A one-answer difference is noise. Report counts ("4 of 22"), not only percentages.
- Readiness going up does not prove visibility will. Say so in every progress report.
