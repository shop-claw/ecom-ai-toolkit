# Retention check catalog (v0.1)

Each check: id, what it reads, pass rule, severity, usual fix. Thresholds come from the store's own 12-month history first, then `knowledge/benchmarks/email-sms-flows.md` (cite the fact id). Score every check as pass, warn, fail or "not measured"; never skip one silently.

| Id | Check | Reads | Pass rule | Severity | Usual fix |
|---|---|---|---|---|---|
| R01 | Core flows exist and are live | flows: status, trigger | welcome, abandoned checkout, browse abandonment, post-purchase, winback, sunset and back in stock exist and are live; vertical extras where they fit (occasion reminder for gifting, replenishment for consumables) | high per missing revenue flow | build the missing flow from the playbook, staged as a draft |
| R02 | Flow swap regression | flow values, 12 months and 30 days; flow status history | a flow switched off or replaced earned no more revenue per recipient than its replacement after 14 days | high | restore the better flow's structure (timing, value split) inside the new one |
| R03 | Flow reach | trigger metric profile counts vs flow recipients | recipients are a plausible share of trigger events for the window; a live flow with 0 recipients always fails | high | read trigger, entry filters, smart sending, consent of the profiles that should have entered, skipped count |
| R04 | Dead clicks | message-level delivered and clicks; template HTML | no message with a meaningful number of deliveries (store history, at least 30) and 0 clicks | high | inspect `<a href>` anchors and dynamic link variables; separate machine opens; then fix the template |
| R05 | Consent | message transactional flag; checkout opt-in; SMS consent on profiles in SMS steps | no marketing content flagged transactional; checkout marketing opt-in present and not pre-ticked; SMS steps reach only SMS-consented profiles | high | consent capture at checkout and forms; remove or gate the SMS step |
| R06 | Tracking | UTM settings on flows and campaigns | UTM on for every live flow and campaign | medium | turn UTM tracking on so analytics can credit email |
| R07 | Hygiene | names, list usage, form status | no live flow named draft or test; no unused list feeding a flow; no forgotten draft forms that should be live | low | rename, archive or publish with owner approval |
| R08 | Campaign fatigue | campaign sends per week, audience size, click rate | full-list sends do not exceed the store's usual cadence while click rate sits below the store's median | medium | targeted sends to engaged segments plus a follow-up to engaged non-openers |
| R09 | List growth | live forms, views (bot-corrected) and submits, welcome entrants per month, lead-ad connection | at least one live form converting at or above the store's own history; welcome entrants match new subscribers | medium | placement, offer, coupon pool, exit intent, connect lead ads to the welcome flow |
| R10 | Channels | SMS / WhatsApp lists and sends; suppression between channels | no consented channel left with zero sends; nobody gets the same message on two channels | low | use SMS for abandoned checkout, cut-offs and launches only; suppress overlap |
| R11 | Attribution | the report itself | window and model stated; email revenue never summed with ad-platform revenue | process | state it in every report |

## Diagnosis order for the common symptoms

**Live flow, 0 sends.** Status and trigger list or metric, then entry and profile filters (an order-count filter can skip every new subscriber), smart sending, sender verification, then the event or list membership of three recent profiles that should have entered, then the skipped count in the UI.

**Opens, no clicks.** Template HTML for real anchors (placeholder text that looks like a button is not a link), link variables that resolve for this trigger, then the sample: how many recipients, how many are customers, how many opens are machine opens. A thin non-customer sample is not a template fault.

**Form views, no submits.** Bot share of views, placement and timing, what the offer is and whether its coupon pool still has codes, mobile rendering.

**Revenue drop after a seasonal swap.** R02 first: compare the replaced flow's revenue per recipient with the new one, then R03 and R05 (a transactional first email reaches non-subscribers; a marketing one does not).
