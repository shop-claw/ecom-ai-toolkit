#!/usr/bin/env python3
"""ShopClaw AEO plan + implementation control.

  python3 aeo_control.py init    <aeo_dir> [--max 20]           findings.json -> plan.json
  python3 aeo_control.py set     <aeo_dir> AEO-03 shipped --note "theme PR #12 merged" [--change-set path]
  python3 aeo_control.py verify  <aeo_dir> [--site F] [--catalog F] [--scorecard F]
  python3 aeo_control.py status  <aeo_dir>                       -> progress.md
  python3 aeo_control.py export  <aeo_dir> --format shopclaw-queue|csv

Task lifecycle: todo -> doing -> shipped -> verified   (or regressed / blocked / dropped)
"shipped" means someone says it's done. Only a re-run check turns it into "verified".
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aeo_common import now_iso, read_json, today, write_json  # noqa: E402

STATUSES = ["todo", "doing", "shipped", "verified", "regressed", "blocked", "dropped"]
GATES = {
    "store-reversible": "owner approves the change-set; agent applies, records prior value, reads back",
    "theme": "change on an unpublished theme copy or a branch; owner previews and publishes",
    "content": "agent drafts; owner approves before publishing",
    "config": "owner action in an admin/CDN/console",
    "offsite": "agent drafts outreach; owner sends; nothing posted by the agent",
    "none": "no store change",
}
# per-product checks that aeo_site_audit.summarize_products emits only when a sampled product hits them
SAMPLED_IDS = {"P0", "A4", "A5", "S0", "S1", "S2", "S3", "S3g", "S4", "S5", "S7", "S8", "S9", "S11", "C1", "C2", "C4"}


def plan_path(d):
    return os.path.join(d, "plan.json")


def phase_for(f, rank):
    if f["owner"] == "offsite" or f["effort"] == "L":
        return "later"
    if f["effort"] == "S" and rank <= 10:
        return "now"
    return "next" if rank <= 15 else "later"


def cmd_init(a):
    d = a.dir
    if os.path.exists(plan_path(d)) and not a.force:
        sys.exit("plan.json exists. Use --force to rebuild (history is lost) or `set` to update tasks.")
    fnd = read_json(os.path.join(d, "findings.json"), {}).get("findings", [])
    brand = read_json(os.path.join(d, "brand.json"), {}) or {}
    keep = fnd[: a.max] + [f for f in fnd[a.max:] if f["layer"] == "visibility"]
    tasks = []
    for i, f in enumerate(keep, 1):
        tasks.append({
            "id": f"AEO-{i:02d}", "finding_id": f["id"], "title": f["fix"], "how": f["how"], "why": f["check"],
            "evidence": f["evidence"][:4], "owner": f["owner"], "effort": f["effort"], "write": f["write"],
            "gate": GATES.get(f["write"], ""), "phase": phase_for(f, i), "priority": f["priority"],
            "status": "todo", "acceptance": f["verify"], "baseline_scope": f.get("scope"),
            "change_set": None, "history": [{"date": today(), "status": "todo", "note": "created from findings"}],
        })
    n = len(tasks) + 1
    tasks.append({"id": f"AEO-{n:02d}", "finding_id": "RERUN", "title": "Re-measure AI visibility with the same prompts",
                  "how": "Same prompts, same engines, same collection method, 21+ days after the first fixes ship. Then aeo_answers.py score --answers answers-<date> and aeo_score.py.",
                  "why": "Readiness fixes are inputs; this measures the outcome.", "evidence": [], "owner": "agent", "effort": "M",
                  "write": "none", "gate": GATES["none"], "phase": "later", "priority": 0, "status": "todo",
                  "acceptance": {"metric": "visibility.recommend_rate", "expect": "measured"}, "baseline_scope": None,
                  "change_set": None, "history": [{"date": today(), "status": "todo", "note": "created"}]})
    plan = {"store": brand.get("brand"), "domain": brand.get("domain"), "created": today(), "updated": now_iso(),
            "baseline": read_json(os.path.join(d, "scorecard.json"), {}),
            "phases": {"now": "days 0-14: quick technical wins", "next": "days 15-45: catalog and content",
                       "later": "days 46-90: off-site, GTIN backfill, re-measure"},
            "tasks": tasks}
    write_json(plan_path(d), plan)
    print(f"plan.json: {len(tasks)} tasks ({sum(t['phase']=='now' for t in tasks)} now, "
          f"{sum(t['phase']=='next' for t in tasks)} next, {sum(t['phase']=='later' for t in tasks)} later)")
    cmd_status(a)


def load_plan(d):
    p = read_json(plan_path(d))
    if not p:
        sys.exit("no plan.json; run init first")
    return p


def cmd_set(a):
    plan = load_plan(a.dir)
    if a.status not in STATUSES:
        sys.exit(f"status must be one of {STATUSES}")
    if a.status == "verified":
        sys.exit("'verified' is set only by `verify` from a re-run check. Use 'shipped'.")
    for t in plan["tasks"]:
        if t["id"] == a.task:
            t["status"] = a.status
            if a.change_set:
                t["change_set"] = a.change_set
            t["history"].append({"date": today(), "status": a.status, "note": a.note or ""})
            plan["updated"] = now_iso()
            write_json(plan_path(a.dir), plan)
            print(f"{a.task} -> {a.status}")
            return
    sys.exit(f"no task {a.task}")


def newest(d, pattern):
    files = sorted(glob.glob(os.path.join(d, pattern)))
    return files[-1] if files else None


def cmd_verify(a):
    d = a.dir
    plan = load_plan(d)
    site = read_json(a.site or newest(d, "site-[0-9]*.json"), {}) or {}
    cat = read_json(a.catalog or newest(d, "catalog-[0-9]*.json"), {}) or {}
    sc = read_json(a.scorecard or os.path.join(d, "scorecard.json"), {}) or {}
    checks = {c["id"]: c for c in (site.get("checks") or []) + (cat.get("checks") or [])}
    changes = []
    for t in plan["tasks"]:
        acc = t.get("acceptance") or {}
        cid = acc.get("check_id")
        if t["status"] in ("dropped",):
            continue
        new_status, note = None, None
        if cid:
            c = checks.get(cid)
            if c is None:
                # check id absent from the new run: for summarized product checks that means no product hit it
                note = f"{cid} not in this run's results"
                if cid in SAMPLED_IDS and site.get("products"):
                    new_status, note = "verified", f"{cid}: no sampled product affected"
                elif cid == "K1b" and (cat.get("summary") or {}).get("source") == "admin":
                    new_status, note = "verified", "K1b: no malformed barcodes in the admin export"
                elif cid == "A0" and site.get("reachable"):
                    new_status, note = "verified", "A0: homepage reachable"
            elif c["status"] == "skip":
                note = f"{cid} skipped in this run (not measurable with these inputs); status unchanged"
            elif c["status"] == "pass" or (c["status"] == "info" and not (c.get("scope") or {}).get("affected")):
                new_status, note = "verified", f"{cid} {c['status']}: {c['evidence'][0] if c['evidence'] else ''}"
            else:
                before = (t.get("baseline_scope") or {}).get("affected")
                after = (c.get("scope") or {}).get("affected")
                prog = f" (affected {before} -> {after})" if before is not None and after is not None else ""
                if t["status"] == "verified":
                    new_status, note = "regressed", f"{cid} back to {c['status']}{prog}"
                else:
                    note = f"{cid} still {c['status']}{prog}"
                    t["progress"] = prog.strip()
        elif acc.get("metric", "").startswith("visibility") and sc.get("visibility"):
            base = ((plan.get("baseline") or {}).get("visibility") or {}).get("recommend_rate")
            now = sc["visibility"].get("recommend_rate")
            note = f"recommend_rate {base} -> {now}"
            if t["finding_id"] == "RERUN" and sc["generated_at"] > plan["created"] and now is not None and \
                    sc.get("inputs", {}).get("visibility") != ((plan.get("baseline") or {}).get("inputs") or {}).get("visibility"):
                new_status = "verified"
        elif acc.get("file"):
            if os.path.exists(os.path.join(d, acc["file"])):
                new_status, note = "verified", f"{acc['file']} present"
        if new_status and new_status != t["status"]:
            if new_status == "verified" and t["status"] == "todo":
                note += " (passed without being marked shipped)"
            t["status"] = new_status
            t["history"].append({"date": today(), "status": new_status, "note": note})
            changes.append(f"{t['id']} -> {new_status}: {note}")
        elif note:
            t["last_check"] = {"date": today(), "note": note}
    plan["updated"] = now_iso()
    plan.setdefault("verifications", []).append({"date": today(), "site": site.get("generated_at"),
                                                 "catalog": cat.get("generated_at"),
                                                 "readiness": (sc.get("readiness") or {}).get("score")})
    write_json(plan_path(d), plan)
    print("\n".join(changes) or "no status changes")
    cmd_status(a)


def cmd_status(a):
    d = a.dir
    plan = load_plan(d)
    tasks = plan["tasks"]
    counts = {s: sum(1 for t in tasks if t["status"] == s) for s in STATUSES}
    base = (plan.get("baseline") or {}).get("readiness", {}).get("score")
    last = (plan.get("verifications") or [{}])[-1].get("readiness")
    lines = [f"# AEO progress: {plan.get('store')} ({plan.get('domain')})", "",
             f"Plan created {plan['created']}, updated {plan['updated'][:10]}.",
             f"Readiness: baseline {base} -> latest {last if last is not None else 'not re-measured'}.",
             "", "| Status | Count |", "|---|---|"] + [f"| {s} | {n} |" for s, n in counts.items() if n] + [""]
    for ph in ("now", "next", "later"):
        lines += [f"## {ph.capitalize()}: {plan['phases'][ph]}", "", "| Task | Status | Owner | Effort | Gate | Last check |", "|---|---|---|---|---|---|"]
        for t in tasks:
            if t["phase"] != ph:
                continue
            lc = (t.get("last_check") or {}).get("note") or t["history"][-1]["note"]
            lines.append(f"| {t['id']} {t['title']} | {t['status']} | {t['owner']} | {t['effort']} | {t['write']} | {lc} |")
        lines.append("")
    stuck = [t for t in tasks if t["status"] == "shipped"]
    if stuck:
        lines += ["## Shipped, not yet verified", ""] + [f"- {t['id']} {t['title']}: re-run the audit to verify `{(t.get('acceptance') or {}).get('check_id', '')}`" for t in stuck] + [""]
    reg = [t for t in tasks if t["status"] == "regressed"]
    if reg:
        lines += ["## Regressed (fix first)", ""] + [f"- {t['id']} {t['title']}: {t['history'][-1]['note']}" for t in reg] + [""]
    path = os.path.join(d, "progress.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"{' '.join(f'{s}={n}' for s, n in counts.items() if n)}. Wrote {path}")


def cmd_export(a):
    plan = load_plan(a.dir)
    if a.format == "csv":
        path = os.path.join(a.dir, "plan.csv")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "phase", "title", "owner", "effort", "gate", "status", "how", "acceptance"])
            for t in plan["tasks"]:
                w.writerow([t["id"], t["phase"], t["title"], t["owner"], t["effort"], t["gate"], t["status"], t["how"],
                            t.get("acceptance")])
    else:
        # Proposals in the ShopClaw tasks/queue.json shape. Only the ShopClaw orchestrator adds them to the queue.
        out = []
        for t in plan["tasks"]:
            if t["status"] in ("verified", "dropped"):
                continue
            out.append({"id": None, "proposed_id": t["id"], "epic": "geo", "title": t["title"], "plain": t["title"],
                        "kind": "owner" if t["owner"] in ("owner", "offsite") else "agent", "cmd": [], "status": "todo",
                        "blockedBy": [], "gating": t["gate"], "assignee": "geo-specialist",
                        "priority": 1 if t["phase"] == "now" else 2 if t["phase"] == "next" else 3,
                        "what": t["how"], "why": t["why"], "impact": "; ".join(t["evidence"][:2]),
                        "acceptance": t.get("acceptance"), "source": "shopclaw-aeo"})
        path = os.path.join(a.dir, "queue-proposals.json")
        write_json(path, out)
    print(f"Wrote {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("dir"); p.add_argument("--max", type=int, default=20); p.add_argument("--force", action="store_true")
    p = sub.add_parser("set"); p.add_argument("dir"); p.add_argument("task"); p.add_argument("status"); p.add_argument("--note"); p.add_argument("--change-set")
    p = sub.add_parser("verify"); p.add_argument("dir"); p.add_argument("--site"); p.add_argument("--catalog"); p.add_argument("--scorecard")
    p = sub.add_parser("status"); p.add_argument("dir")
    p = sub.add_parser("export"); p.add_argument("dir"); p.add_argument("--format", choices=["shopclaw-queue", "csv"], default="shopclaw-queue")
    a = ap.parse_args()
    {"init": cmd_init, "set": cmd_set, "verify": cmd_verify, "status": cmd_status, "export": cmd_export}[a.cmd](a)


if __name__ == "__main__":
    main()
