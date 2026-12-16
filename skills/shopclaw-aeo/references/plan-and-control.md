# Plan and control

## plan.json (from `aeo_control.py init`)

Each task: id (AEO-01...), finding_id, title, how, why, evidence, owner (agent | dev | owner | offsite), effort (S/M/L), write class, gate, phase, status, acceptance, baseline_scope, change_set, history.

Phases:
- **now (days 0-14)**: small fixes with high priority, mostly templates, robots, agent files, policies.
- **next (15-45)**: catalog and content work in batches, best sellers first.
- **later (46-90)**: GTIN backfill, off-site work, re-measure visibility.

## plan.md (for the owner)

```
# AEO plan: <store>, <date>
Readiness <n>/100 today. Visibility: recommended in <x> of <y> answers (<engines>, one sample).
## This week (approve these)
- [ ] Change-set 1: product JSON-LD + GTIN output (AEO-01, 02, 03). Dev, theme copy, 1 day. Verifies S1, S3g, S8.
## Weeks 3-6
## Weeks 7-13
## How we'll know
Re-run on <dates>; re-measure visibility on <date> with the same prompts.
```
Group tasks into change-sets the owner can approve in one decision; never one approval per field.

## Gates by write class

| write | Gate |
|---|---|
| store-reversible | approved change-set; agent re-fetches, records prior value, writes one canary then batches of 25, reads back each |
| theme | unpublished theme copy or branch; owner previews; publish is the owner's click |
| content | agent drafts; owner approves before it goes live |
| config | owner does it in admin/CDN/console; agent gives exact steps |
| offsite | agent drafts; owner sends or posts |

## Status lifecycle

`todo -> doing -> shipped -> verified`, plus `regressed`, `blocked`, `dropped`.
- `shipped` is a claim. `aeo_control.py set <dir> <id> shipped --note ... --change-set ...`.
- `verified` only comes from `aeo_control.py verify` after a re-run shows the check passing.
- A previously verified check that fails again becomes `regressed` and leads the next report.
- A task whose check passes without being marked shipped is verified with a note (someone fixed it elsewhere: find out who).

## Cadence

| When | Run |
|---|---|
| After each shipped change-set | site audit (and catalog if catalog tasks), `verify`, read-back from Shopify |
| Weekly | `status`, report to owner: shipped, verified, regressed, next 3 |
| Day 21+ after the first fixes, then monthly | visibility re-measure: same prompts, engines, market, method, into `answers-<date>/`; `aeo_answers.py score <dir> --answers <dir>/answers-<date>`; compare with baseline |
| Monthly | traffic.json refresh (AI referral sessions, orders) |

In a ShopClaw store brain: export `queue-proposals.json` and let the orchestrator queue tasks.

## Progress report to the owner

1. What shipped and what verified since last time (task ids, check ids).
2. Regressions, with the evidence.
3. Readiness then and now (same inputs).
4. Visibility then and now, counts and engines, sample caveat. If nothing moved yet, say so plainly.
5. AI referral traffic then and now, if measured.
6. Next 3 actions and what needs the owner's approval.
