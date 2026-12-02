---
type: change-set
date: <YYYY-MM-DD>
slug: <short-slug>
store: <shop-domain>
plan_tasks: [AEO-01, AEO-02]
verifies: [S1, S3g, S8]
status: proposed   # proposed | approved | rejected | partially-approved | applied | verified
applied: false
---

# Change-set: <title>

> NOT APPLIED. Nothing changes in the store until the owner approves the items below.

## What and why
Findings fixed (check ids, evidence lines), and the expected effect stated honestly (readiness checks that will pass; visibility is measured later, not promised).

## Items

### Item 1: <title>
- Resource: <product / theme file / policy / setting, with id or handle>
- Write class: store-reversible | theme | content | config
- Before (read live on <date>):
  ```
  <current value or "none">
  ```
- After:
  ```
  <new value / diff>
  ```
- Approve? [ ]

## Apply plan
Order of operations, canary first, batch size, read-back after each write. Theme: unpublished copy name, preview URL.

## Verify
Commands: site audit / catalog audit / `aeo_control.py verify`, and the Shopify read-back query.

## Rollback
Re-fetch the current value first (a human may have edited it), then write back the recorded "Before".
