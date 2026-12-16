---
name: "ecorn-impact-report"
description: "Measure what an implemented CRO or speed plan actually changed, and publish it as an ECORN-branded impact report plus a testing playbook. Use after implementation, when the audit is done and work has shipped."
---

# ECORN impact report

Runs after `ecorn-cro-audit` or `ecorn-cro-audit-v2`, once work has shipped. Answers one question with evidence: what did the implementation change, and what cannot be attributed to it. Output is an ECORN-branded Artifact page plus an A4 PDF, and a second document with the testing programme.

Never report a lift without naming what else changed in the same window. The failure mode of this report is taking credit for a season, an ad budget or a platform change.

## 1. Intake, before anything else

Ask these four in one message and wait for the answers. Do not start pulling data on assumptions.

**1.1 What is connected.** Call `ListConnectors` and read the result rather than guessing. Name what is live and what is missing: Shopify, GA4 or another analytics source, ClickUp, GitHub, Klaviyo. A connector in `needs_reconnect` is not connected; say so and ask for a reconnect.

**1.2 Was there an audit, and where is it.** Search the project for the audit doc and the ClickUp or artifact links (`project_search` for the store name, then `project_read`). Read it before measuring: the baseline numbers, the findings and the promised scenarios all come from there. If no audit exists, say plainly that this becomes a first measurement with no baseline, and that the first report can only establish one.

**1.3 What work was actually done.** Always ask for ClickUp (optional to have, mandatory to ask about) and for GitHub (optional). With ClickUp: find the client space, pull every task with `clickup_filter_tasks` including closed ones, and take `date_closed` for the ship timeline. With GitHub: read the theme repo commit history for the same window, which is the most reliable ship log there is.

**1.4 The reporting window.** Before period is the audit baseline window. After period runs from the first ship date to today. Confirm both dates with the person, because an after window that starts before the first deploy drags the result down.

## 2. Fallbacks, in order

**No connectors at all.** Work in the browser: Claude in Chrome if it is there, otherwise the built-in browser. Shopify admin needs passkey verification, which only the person can do, so open the admin, ask them to verify, and continue once they confirm. Note that `admin.shopify.com` may be blocked by the extension's site permissions; if it is, ask them to allow that domain rather than giving up.

**No source of truth for completed work** (no ClickUp, no GitHub, no Shopify theme change log). Ask the person for a written list: what shipped, on what date, on which page. Say why it matters: without dates the report cannot line up changes against the metric curve, and every conclusion becomes a guess. If they cannot produce dates, drop the timeline section and report only the aggregate before/after, flagged as unattributable.

**No analytics access.** Then this is not an impact report. Offer the two honest substitutes: a live verification of what shipped plus PageSpeed and CrUX field data, or a wait until access is granted. Do not model impact from benchmarks and present it as measurement.

## 3. Measure

### 3.1 Volumes per day, not totals

Before and after windows are almost never the same length. Compare sessions, add to cart, reached checkout, orders and revenue per day. This is the headline table and usually the only place the work looks unambiguously good.

### 3.2 Rates as rates

Session to cart, cart to checkout, checkout to order, session to order, AOV, returning customer rate. Expect the site-wide conversion rate to fall whenever paid traffic was switched on during the window. Explain it, do not hide it.

### 3.3 The honest view: conversion by landing page type

This is what separates the pages that were rebuilt from the traffic pointed at them. In Shopify Analytics open a new exploration and run the same ShopifyQL on both windows:

```
FROM sessions
  SHOW sessions, conversion_rate
  GROUP BY landing_page_type
  SINCE 2026-09-18 UNTIL 2026-10-26
  ORDER BY sessions DESC
```

The exploration URL carries the query in a `ql` parameter, so the second window is one navigation with the dates swapped, no UI clicking. Also compute sessions per day per landing type: a page whose daily traffic is unchanged but whose conversion moved is the cleanest evidence a rebuild worked.

### 3.4 Speed, when a speed audit exists

PageSpeed Insights on the same three pages as the audit, mobile. Report both layers and never only one: Lighthouse lab scores against the audit targets, and Chrome UX Report field data, which is what real users got. A store can pass Core Web Vitals in the field while the lab score stays low because apps added blocking JavaScript after the optimisation. Say that explicitly when it happens.

### 3.5 Verify on the live site

Open the store and confirm each shipped item is actually live, in the browser, the same day. Tasks marked done and work visible to a visitor are different things. Anything that cannot be seen goes in the report as unverified, not as delivered.

## 4. Caveats, mandatory section

Every impact report carries a short block naming what else moved in the window. Check all of these and include the ones that apply:

- Platform measurement changes. Shopify changed session counting on 21 Sep 2026 and marks it in the UI as "Definition change"; GA4 model changes do the same. If the marker sits inside the window, session-based rates are indicative, not exact.
- Seasonality. Compare the same dates last year when the client's category has a season.
- Paid spend starting, stopping or changing mix inside the window.
- Bot and data-centre traffic, if it was never filtered.
- Catalogue or price changes, stockouts, shipping policy changes.

## 5. Structure of the report

1. Summary: five findings, then stat tiles. Lead with per-day volumes, then the page-level win, then the honest drop.
2. Method: windows, source, why per-day.
3. The real result: landing page type chart and table, then two or three finding cards (what worked, what to watch, what is still a gap).
4. Speed, if applicable: lab table plus a field-data callout.
5. Traffic: what else changed, with the caveats block.
6. What this means: four next levers.
7. Sources: every query, tool and date, so the client can reproduce it.

Close with a single line the client can repeat to their own team, for example: the store earns more per day, the rebuilt page converts better, and the headline percentage is down because cold paid traffic arrived.

## 6. The companion testing playbook

Ship a second document whenever the client will keep changing the store. It carries:

- **The constraint table.** Required sample per variant at the client's real baselines for +40% and +20% effects, with a verdict column. Compute it: `n = 16 * p * (1 - p) / (p * mde)^2` per arm, 80% power, 95% two-sided. At a few hundred orders a month, orders are never a decision metric; add to cart and clicks are.
- **Tooling.** Prefer free and open source: PostHog (open source, free to 1M events, flags plus funnels plus replay in one place) or GrowthBook (open source, self-hosted, stronger stats, reads from the client's warehouse). Microsoft Clarity for replay, free at any volume. Paid theme testing apps (Shoplift, Intelligems) are worth it only past roughly 300 orders a month; say so rather than selling them early.
- **Setup, step by step with code.** Bot filter, analytics install, the six funnel events, the no-flicker variant pattern (render both variants in the theme, set a class on the root element before paint, hide the losing half with CSS; never redirect splits), and an A/A test for five days before any real test.
- **The queue.** Five tests maximum, each with hypothesis, variants, primary metric and baseline, required sample, run length, setup location in the theme and a decision rule including what to do when there is no difference.
- **What not to test.** Changes with too few events get shipped to 100% with a measurement plan and a stop rule, and email gets a 10% holdout instead of a split.
- **Cadence and effort.** Weekly 15-minute reading, monthly 30-minute review, a ship log line for every deploy, and an hours table for standing the programme up.

## 7. Build and deliver

Use the ECORN report system: `brand.css`, `build.py` and the Playwright render script, stored in the project doc `claude/ecorn-audit-template.md` and inlined in the `ecorn-cro-audit` skill. Write each document as an HTML fragment with `{{CSS}}` and `{{logo}}` placeholders, build, render A4 PDFs, publish each as its own Artifact and write the PDFs to /mnt/user-data/outputs.

Brand: black #090909, violet #C48EF6 (#7A3FD0 on light), green #06B178, paper #F3F3F1, Roboto Condensed plus JetBrains Mono, uppercase cover headline, no em dashes.

For before/after charts use paired bars: a grey "before" bar above a coloured "after" bar, each with its own value label, green when the change is good and red when it is not. Never stack the two inside one track, it reads as a single bar.

Check the PDF once with `pdftoppm` and a montage before delivering, then save a summary of the numbers and links to the project.

## 8. Honesty rules

- Report what moved, then immediately what else could explain it.
- A page that was rebuilt and whose daily traffic is flat is the only clean attribution available without tests. Lead with it and say why it is clean.
- Never convert an unmeasurable change into an estimated lift.
- Name the work that did not ship and the metric that got worse, in the same report as the wins.
- If the programme shipped without measurement in place, say that too, and fix it in the playbook rather than quietly skipping it.