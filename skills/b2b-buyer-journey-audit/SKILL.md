---
name: b2b-buyer-journey-audit
description: "Walk one wholesale buying task from product lookup to quote or reorder. Use for b2b buyer journey audit requests with buyer role, location, task, expected outcome and a storefront URL or screenshots."
---

# B2B Buyer Journey Audit

Choose a real buying task, such as reordering a known part number. Follow the path through search, product detail, account pricing and the quote or order handoff. The report separates visible friction from questions that require an authenticated buyer or an ERP owner.

## Inputs

Buyer role, location, task, expected outcome and a storefront URL or screenshots.

## Workflow

1. Keep role, market and company location fixed. For every step record expected behavior, observed behavior, evidence and confidence. Distinguish public pages, approved test accounts and operator-supplied records.
2. Treat a hidden company price or ERP handoff as unverified unless the input includes authorized evidence for that role. Distinguish ordinary sign-in from a blocker. If a buyer cannot proceed, downstream steps may remain untested.
3. Return the shortest reproducible shopper path, the earliest evidenced blocker and a fix or investigation with a concrete retest. Stop before creating a real quote or order.

## First run

Map the test buyer’s reorder journey from the four observations. Identify the first observed blocker, the unverified step and one acceptance criterion for a fix.

### Sample input

```text
Fictional distributor, approved test buyer for North branch.
1. Search for part AX-12 returns the correct pack.
2. Product page shows a pack of 10 and a minimum of 2 packs.
3. In the signed-in test buyer view, clicking Request quote opens an empty form that requires the part number and quantity again.
4. ERP quote receipt is outside the supplied evidence.
```

### Expected sample result

First observed friction is re-entering the known part and quantity. ERP receipt remains unverified. Retest by selecting 2 packs of AX-12 and confirming the quote draft carries AX-12 and 2 packs.
