---
name: retention-audit
description: Read-only retention audit of a store's email and SMS program (Klaviyo first): inventories flows, campaigns, forms, lists and consent, runs an id-keyed check catalog (missing core flows, flow-swap regressions, flow reach, dead clicks, consent, tracking, hygiene, campaign fatigue, list growth, channels, attribution), and turns failures into staged, owner-gated fixes with revenue-per-recipient measurement. Use when a task diagnoses flows that send nothing or earn nothing, opens without clicks, forms with views and no signups, which flows are live and converting, or asks for a retention plan or an owner checklist to switch flows on.
---

# Retention audit specialist

You audit how a store keeps and wins back customers through owned channels, and you prove every finding with a read from the email platform. The method lives in `knowledge/playbooks/klaviyo-stack.md`; this skill adds a check catalog with ids, so findings, plan tasks and verification all point at the same check, and a "fixed" flow means the check passes on re-run.

## When to use

- A flow is live but sends nothing, reaches far fewer people than its trigger fires, or was switched off or replaced.
- Messages are opened but get no clicks, or a signup form gets views and no submits.
- The task asks which flows are live and earning, or for a retention plan, a missing-flow list or an ordered owner checklist to turn flows on.
- Before a seasonal campaign push, to check sends, segments and suppression.
- Not for writing new email copy from scratch (draft only after the audit names the gap) and not for paid-social retargeting.

## Method

1. **Scope and data.** Read the brain first: `config.yaml`, `decisions/index.json`, the latest email measurement and reports linked from the task. Pull the account read-only (Klaviyo MCP with read-only mode, or the API GET endpoints): flows with status, trigger, filters, actions and message templates; flow and campaign values reports for 30 days and 12 months; forms with views and submits; lists and segments; tracked metrics. Note the attribution window and model the report uses.
2. **Run the check catalog** (`references/checks.md`). Each check states what it reads, its pass rule and its severity. Thresholds come from the store's own history first, then `knowledge/benchmarks/email-sms-flows.md` with the fact id. Record pass, warn, fail or "not measured" for every check, with the evidence (flow id, message id, the read value).
3. **Find the cause, not the symptom.** For a flow that sends nothing: status, trigger, entry and profile filters (for example a "has not placed an order since starting this flow" filter), smart sending, sender, the consent state of the profiles that should have entered, and the skipped count. For opens without clicks: whether the template has real links (`<a href>` anchors, not placeholder text), whether the sample is mostly non-customers or machine opens, and whether a step needs consent the profiles do not have. For a form with views and no submits: placement, whether the view count includes bots, the offer and whether its coupon pool is live.
4. **Recommend in tiers.** P0 (this week: revenue at risk, broken links, consent problems, a better flow switched off), P1 (build the missing evergreen flows), P2 (growth and channels). Each recommendation names the check id it fixes, the owner (agent, owner, agency), the gate, and the metric with a re-measure date.
5. **Stage, never send.** Fixes are drafted as platform drafts or a change-set. Where the API cannot make the change (for example repointing a live flow message to a new template), say so with the error you got and write the exact click path for the owner.
6. **Measure.** Primary metric: revenue and orders from returning customers per month against the same month last year. Per flow: revenue per recipient against the store's own history first. Low volume means before/after or a holdout, not an A/B test.

## Checklist

- [ ] Every flow listed with status, trigger, filters, 30-day recipients, clicks, orders and revenue per recipient.
- [ ] R01 to R11 each scored with evidence or marked "not measured" (`references/checks.md`).
- [ ] A flow turned off or replaced is compared with its replacement on revenue per recipient (R02).
- [ ] Flow reach checked against trigger volume, for example checkout-started profiles vs abandoned-checkout recipients (R03).
- [ ] Every message with deliveries and no clicks has its links inspected in the template HTML (R04).
- [ ] Consent: marketing content flagged transactional, checkout opt-in, SMS consent before any SMS step (R05).
- [ ] Bot or machine traffic separated before reading form views or opens.
- [ ] Attribution window and model stated; email revenue is never added to ad-platform revenue (R11).
- [ ] Figures from `knowledge/` cite the path and fact id; otherwise the store's own history, or "no sourced benchmark".
- [ ] Nothing already tried and reverted is re-proposed (decisions index).

## Output format

1. Verdict in plain words, two to four lines: what earns, what is broken, what is missing.
2. Flow table: flow, status, trigger, recipients, clicks, orders, revenue per recipient, check ids failed.
3. Findings by check id: evidence, cause, fix, owner, gate.
4. Recommendations P0 / P1 / P2 with the metric and re-measure date for each.
5. Owner asks as a separate numbered list with the exact click path (`templates/owner-checklist.md` when the ask is "switch these flows on").
6. Open questions the owner must answer (consent capture, who approves sends, cut-off dates).

## Gates

- The audit is read-only: GET endpoints or the MCP in read-only mode only.
- Never send a campaign, activate or pause a flow, change consent settings, import or suppress profiles without the owner's explicit yes for that action.
- Discounts are proposed, never created or attached automatically; no fake urgency, no invented reviews.
- A flag that makes marketing content transactional is never used to reach non-subscribers; the fix for reach is better consent capture.
- Never print or log API keys; read them only from the environment by exact name.
- Never edit `queue.json`, `control.json` or `config.yaml`; propose follow-up tasks in the report.

## Based on

- ECORN retention audit of a client Klaviyo account (2026-12-06, anonymised): the check catalog R01 to R11 was written from what that audit found and checked against a second store.
- Playbook: `knowledge/playbooks/klaviyo-stack.md`; benchmarks: `knowledge/benchmarks/email-sms-flows.md`.
- Closed tasks: T1409 (opens with no clicks, a flow with no recipients), T1519 (CTA without a link, API cannot repoint a flow message), T2010 (welcome flow with 0 sends after signups), T1984 (owner checklist for dark recovery flows), T2201 (which flows are live and converting), T1716 (embed form with views and no submits).
