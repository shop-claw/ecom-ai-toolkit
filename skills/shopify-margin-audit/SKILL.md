---
name: shopify-margin-audit
description: "Find variants priced below your target gross margin. Use for shopify margin audit requests with variant IDs or SKUs, selling prices, unit costs, currency and target gross margin."
---

# Shopify Margin Audit

Set a margin floor and supply prices and unit costs in one currency on the same tax basis. The audit ranks variants by their gap below the floor and calculates the selling price each one would need to reach it.

## Inputs

Variant IDs or SKUs, selling prices, unit costs, currency and target gross margin.

## Workflow

1. Group by currency and tax basis. Use realized unit price if supplied for a discount analysis, otherwise describe the result as a listed-price margin. Ask for the floor if absent.
2. For positive price, margin = (price - cost) / price. Treat a missing cost or nonpositive price as unresolved. Keep recorded zero cost distinct from a missing cost and flag it for confirmation. Handle duplicate SKUs using variant IDs if available.
3. For a floor below 100%, minimum price = unit cost / (1 - floor). Round up to the currency’s minor unit. Rank by percentage-point gap. State the cost basis and leave prices unchanged.

## First run

Using the sample and a 40% gross margin floor, calculate gross margin per SKU, rank exceptions and show the minimum target price. List missing costs separately.

### Sample input

```text
Currency USD; prices and costs exclude tax; floor 40%.
SKU,price,unit_cost
BAG-A,40.00,30.00
BAG-B,50.00,25.00
BAG-C,32.00,
```

### Expected sample result

BAG-A has 25% gross margin, 15 percentage points below the floor. Minimum price $50.00. BAG-B clears the floor at 50%. BAG-C needs a unit cost.
