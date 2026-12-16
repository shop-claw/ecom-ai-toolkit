---
name: shopify-markets-price-check
description: "Catch market price discrepancies before a Shopify price update. Use for shopify markets price check requests with ERP and Shopify fixed-price exports, market-to-currency mapping and stable variant keys."
---

# Shopify Markets Price Check

Match one source price to one Shopify market price using a market and variant key. Validate currency and sale-price relationships first. The report shows proposed differences and ambiguous records that need an owner’s decision.

## Inputs

ERP and Shopify fixed-price exports, market-to-currency mapping and stable variant keys.

## Workflow

1. Check timestamp, market, currency, tax basis and variant-key uniqueness in each input. Quarantine every row with an ambiguous key. Parse money as decimal amounts in the market currency.
2. A positive fixed price is required. Normalize the feed’s documented empty compare-at sentinel before comparing. Flag a positive compare-at amount below the selling price. Keep currencies separate.
3. Split results into matching, changed, source-only, Shopify-only and invalid. Report absence as a reconciliation exception. A partial export gives no evidence that a price should be deleted.

## First run

Reconcile the demo UK feed with the UK Shopify export. Show one proposed change, any invalid row and unmatched variants. Keep this a read-only comparison.

### Sample input

```text
UK market uses GBP. Columns are SKU, currency, price, compare_at.
ERP
MUG-A,GBP,12.00,15.00
MUG-B,EUR,10.00,
MUG-C,GBP,14.00,
Shopify UK
MUG-A,GBP,11.50,15.00
MUG-D,GBP,9.00,
```

### Expected sample result

MUG-A differs by £0.50. MUG-B is invalid for this market because the feed uses EUR. MUG-C is source-only and MUG-D is Shopify-only. Neither unmatched row authorizes a deletion.
