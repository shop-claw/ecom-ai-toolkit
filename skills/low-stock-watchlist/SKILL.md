---
name: low-stock-watchlist
description: "See which variants are already out of stock or close to your reorder threshold. Use for low stock watchlist requests with available units by variant and fulfillment location, timestamp and a low-stock threshold."
---

# Low Stock Watchlist

Choose the locations that can fulfill the orders in question. Compare available stock with a threshold and highlight the most urgent variants. The result gives merchandising a starting point for a stock check or a review of a promotion.

## Inputs

Available units by variant and fulfillment location, timestamp and a low-stock threshold.

## Workflow

1. Establish whether the task concerns a location or a pooled fulfillment group. Pool units only when the locations actually fulfill the same orders. Use available-to-sell units at a consistent snapshot.
2. Flag zero or negative availability first, then positive quantities at or below the threshold in ascending order. Put blank or untracked quantities in an unknown section.
3. Show variant, location, units, threshold and proposed follow-up. Claims about active ads or reorder dates require campaign or lead-time data respectively.

## First run

Build a location-level watchlist at a threshold of 5 units. Keep out-of-stock and unknown quantities separate and suggest the first operational check.

### Sample input

```text
One market and one location: East. Threshold 5 units.
SKU,location,available
PINE-S,East,0
PINE-M,East,4
PINE-L,East,8
PINE-XL,East,
```

### Expected sample result

PINE-S is out of stock. PINE-M has 4 available and is on the watchlist. PINE-L is above threshold. PINE-XL needs a stock figure. Check inbound stock for PINE-S first.
