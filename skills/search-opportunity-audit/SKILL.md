---
name: search-opportunity-audit
description: "Choose the next Shopify pages to improve using first-party search data. Use for search opportunity audit requests with Search Console exports with dates, market, device and page or query dimensions."
---

# Search Opportunity Audit

Start with comparable search periods and the right level of detail. Use query-and-page data when available to check intent and competition between pages. Rank opportunities by buyer relevance, evidence and effort, and record how the team will evaluate the change.

Based on OpenSEO (MIT). Adapted from the OpenSEO `seo-audit` skill, https://github.com/every-app/open-seo, Copyright (c) 2026 Ben Senescu, used under the MIT License.

## Inputs

Search Console exports with dates, market, device and page or query dimensions.

## Workflow

1. Identify grain first. Separate aggregate page and query exports cannot be joined as if rows are matched. For page-query attribution use a combined export or filter the page before exporting its queries.
2. Calculate CTR as total clicks divided by total impressions. Compare similar date windows with matching filters. Flag small samples, shifting average position, seasonality or a changed query mix before interpreting movement.
3. Rank a bounded list by likely buyer intent, quality of evidence and effort. For each item give page, query context, observation, hypothesis, change and validation window. Include an explicit request for missing evidence that could reverse the ranking.

## First run

Compare the two periods in the demo. Calculate weighted CTR, identify the first page to investigate and name a check that distinguishes a snippet problem from a change in query mix.

### Sample input

```text
Fictional Search Console page-level export, same country and device, two consecutive 28-day periods. Rows give page, previous clicks/impressions, current clicks/impressions.
/collections/canvas: 80/4000, 40/4000
/products/linen: 30/1000, 40/1000
```

### Expected sample result

Canvas CTR falls from 2% to 1%. Linen rises from 3% to 4%. Weighted CTR across both pages falls from 2.2% to 1.6%. Investigate Canvas first. Inspect its query mix, position and snippet before proposing an edit.

## License

This skill is MIT licensed as part of this repository. It is adapted from OpenSEO (https://github.com/every-app/open-seo), Copyright (c) 2026 Ben Senescu, also MIT licensed. Both notices apply: keep them when you copy or modify this file.
