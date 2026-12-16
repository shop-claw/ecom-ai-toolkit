---
name: post-purchase-upsell-audit
description: "Find out which orders saw a post-purchase offer and why others missed it. Use for post-purchase upsell audit requests with aggregated order counts, eligibility reasons, offer impressions by payment method and date range."
---

# Post-Purchase Upsell Audit

Review one offer over one date range. Separate orders that were eligible from those that actually saw the offer, then inspect the recorded reasons for missed impressions. The next test targets a documented gap in reach or performance.

## Inputs

Aggregated order counts, eligibility reasons, offer impressions by payment method and date range.

## Workflow

1. Use aggregated counts without customer identifiers. Define one eligible order, an order where the offer was displayed, and a purchase. Deduplicate orders when input contains multiple events.
2. Calculate reach = displayed orders / all orders and delivery = displayed orders / eligible orders. Use unknown for a zero denominator. Check that displayed ≤ eligible ≤ total for each cohort or flag inconsistent definitions.
3. Rank the missed eligible orders by cohort. Quote only logged reason codes or verified rule settings as causes. Recommend one test and a success metric such as incremental upsell revenue per eligible order.

## First run

Calculate offer reach across all orders and delivery among eligible orders. Give one test for a missed cohort and list the evidence needed to confirm its cause.

### Sample input

```text
Fictional cohorts for one offer and week.
method,total,eligible,displayed,known_reason
wallet-A,40,0,0,excluded by the recorded offer configuration
wallet-B,30,25,20,reason missing for 5 eligible orders
card,30,30,30,
```

### Expected sample result

Reach is 50/100 = 50%. Delivery among eligible orders is 50/55 = 90.9%. Inspect the five missing wallet-B impressions. For wallet-A, test an alternative supported placement and measure revenue per order in that cohort.
