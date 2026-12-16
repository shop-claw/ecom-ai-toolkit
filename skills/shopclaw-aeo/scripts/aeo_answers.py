#!/usr/bin/env python3
"""ShopClaw AEO answer tooling: build the paste pack, then score collected AI answers.

  python3 aeo_answers.py pack  <aeo_dir>                      -> <aeo_dir>/paste-pack.md
  python3 aeo_answers.py score <aeo_dir> [--answers DIR] [--out FILE]

<aeo_dir> holds brand.json, prompts.md and answers/<engine>/<prompt-id>.md.
prompts.md lines look like:
  - [p01] {type=best; words=buyer; stage=decide} best espresso grinder under $500

Scoring finds names and links. Whether an answer RECOMMENDS a brand needs reading: fill the
"recommended" list of each answer in the output JSON (brands presented as a good pick, in order),
then run score again. Your lists and any "reason_override" are kept.
"""
from __future__ import annotations

import argparse
import collections
import glob
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aeo_common import now_iso, read_json, write_json  # noqa: E402

PROMPT_RX = re.compile(r"^\s*[-*]\s*\[(?P<id>[\w-]+)\]\s*(\{(?P<tags>[^}]*)\})?\s*(?P<text>.+?)\s*$")
URL_RX = re.compile(r"https?://[^\s)\]>\"'`]+")
REASONS = ["won", "open_ground", "not_in_running", "cited_not_picked", "named_not_picked", "wrong_facts"]


def load_prompts(path):
    prompts = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = PROMPT_RX.match(line)
            if not m:
                continue
            tags = {}
            for part in (m.group("tags") or "").split(";"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    tags[k.strip()] = v.strip()
            prompts.append({"id": m.group("id"), "text": m.group("text"), **tags})
    return prompts


def brand_terms(brand):
    """Return {display_name: {"terms": [...], "domain": str}} for the store and competitors."""
    out = {brand["brand"]: {"terms": [brand["brand"]] + brand.get("aliases", []), "domain": brand.get("domain", ""), "own": True}}
    for name, c in (brand.get("competitors") or {}).items():
        if isinstance(c, str):
            c = {"domain": c}
        out[name] = {"terms": [name] + c.get("aliases", []), "domain": c.get("domain", ""), "own": False}
    return out


def term_rx(term):
    body = r"\s+".join(re.escape(t) for t in term.split())
    return re.compile(r"(?<![\w])" + body + r"(?![\w])", re.IGNORECASE | re.UNICODE)


def first_pos(text, terms, domain, confusers):
    best = None
    for t in [x for x in terms if x] + ([domain] if domain else []):
        for m in term_rx(t).finditer(text):
            # skip if the sentence is about a known namesake
            start = text.rfind(".", 0, m.start()) + 1
            end = text.find(".", m.end())
            sent = text[start: end if end > 0 else len(text)].lower()
            if any(c.lower() in sent for c in confusers):
                continue
            if best is None or m.start() < best:
                best = m.start()
            break
    return best


def host(u):
    h = urllib.parse.urlparse(u).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def cmd_pack(d):
    brand = read_json(os.path.join(d, "brand.json"), {})
    prompts = load_prompts(os.path.join(d, "prompts.md"))
    engines = brand.get("engines") or ["chatgpt", "perplexity", "gemini", "google-ai-mode", "copilot"]
    lines = [f"# Paste pack: {brand.get('brand', '')} ({len(prompts)} prompts)", "",
             "How to collect (consumer apps, not APIs):",
             "1. Use a temporary / incognito chat so your own history does not shape the answer. Logged out where the app allows.",
             f"2. Market: {brand.get('market', 'your main market')}. If you are not there, use a VPN to that country and say so in the run log.",
             "3. Paste each prompt exactly. Copy the full answer with the app's copy button (keeps links).",
             "4. Save to answers/<engine>/<id>.md, e.g. answers/chatgpt/p07.md. Shopping cards: paste product names, store names and prices too.",
             "5. Google: AI Mode tab -> answers/google-ai-mode/. If an AI Overview shows on normal results, save it to answers/ai-overview/.",
             "", f"Engines for this run: {', '.join(engines)}", ""]
    for p in prompts:
        tag = ", ".join(f"{k}={v}" for k, v in p.items() if k not in ("id", "text"))
        lines += [f"## {p['id']}  ({tag})", "", "```", p["text"], "```", ""]
    path = os.path.join(d, "paste-pack.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"Wrote {path}")


def rate(n, d):
    return round(n / d, 3) if d else None


def metrics(rows, own):
    n = len(rows)
    filled = [r for r in rows if r.get("recommended") is not None]
    recs = collections.Counter()
    for r in filled:
        for b in r["recommended"]:
            recs[b] += 1
    total_recs = sum(recs.values())
    return {
        "answers": n,
        "mention_rate": rate(sum(1 for r in rows if own in r["named"]), n),
        "citation_rate": rate(sum(1 for r in rows if r["own_cited"]), n),
        "recommend_rate": rate(sum(1 for r in filled if own in r["recommended"]), len(filled)),
        "first_place": sum(1 for r in filled if r["recommended"][:1] == [own]),
        "recommendations_filled": len(filled),
        "share_of_voice": {b: rate(c, total_recs) for b, c in recs.most_common()},
        "mentions_by_brand": dict(collections.Counter(b for r in rows for b in r["named"]).most_common()),
    }


def cmd_score(d, answers_dir=None, out=None):
    brand = read_json(os.path.join(d, "brand.json"))
    if not brand:
        sys.exit(f"no brand.json in {d}")
    prompts = {p["id"]: p for p in load_prompts(os.path.join(d, "prompts.md"))}
    answers_dir = answers_dir or os.path.join(d, "answers")
    out = out or os.path.join(d, "visibility.json" if os.path.basename(answers_dir.rstrip("/")) == "answers"
                              else f"visibility-{os.path.basename(answers_dir.rstrip('/'))}.json")
    prev = {(r["engine"], r["id"]): r for r in (read_json(out, {}) or {}).get("answers", [])}
    brands = brand_terms(brand)
    own = brand["brand"]
    own_domain = host("https://" + brand.get("domain", "").replace("https://", "").replace("http://", ""))
    confusers = [t for c in brand.get("not_confused_with", []) for t in ([c.get("domain", "")] + c.get("terms", [])) if t]
    rows = []
    for fp in sorted(glob.glob(os.path.join(answers_dir, "*", "*.md"))):
        engine = os.path.basename(os.path.dirname(fp))
        pid = os.path.splitext(os.path.basename(fp))[0]
        if pid not in prompts:
            continue
        with open(fp, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        if len(text.strip()) < 20:
            continue  # failed or empty collection: not counted as absence
        found = []
        for name, b in brands.items():
            pos = first_pos(text, b["terms"], b["domain"], confusers if b["own"] else [])
            if pos is not None:
                found.append((pos, name))
        named = [n for _, n in sorted(found)]
        urls = URL_RX.findall(text)
        domains = sorted({host(u) for u in urls if host(u)})
        own_cited = any(dm == own_domain or dm.endswith("." + own_domain) for dm in domains)
        p = prompts[pid]
        old = prev.get((engine, pid), {})
        row = {"engine": engine, "id": pid, "prompt": p["text"], "type": p.get("type"), "words": p.get("words"),
               "stage": p.get("stage"), "named": named, "own_cited": own_cited, "cited_domains": domains,
               "searched": bool(urls), "recommended": old.get("recommended"),
               "reason_override": old.get("reason_override"), "note": old.get("note", "")}
        if row["reason_override"] in REASONS:
            row["reason"] = row["reason_override"]
        elif row["recommended"] is None:
            row["reason"] = None
        elif own in row["recommended"]:
            row["reason"] = "won"
        elif not row["recommended"]:
            row["reason"] = "open_ground"
        elif own_cited:
            row["reason"] = "cited_not_picked"
        elif own in named:
            row["reason"] = "named_not_picked"
        else:
            row["reason"] = "not_in_running"
        rows.append(row)

    disc = [r for r in rows if r["type"] != "branded"]
    by = lambda key: {k: metrics([r for r in disc if (r.get(key) or "-") == k], own)  # noqa: E731
                      for k in sorted({(r.get(key) or "-") for r in disc})}
    cited = collections.Counter(dm for r in disc for dm in r["cited_domains"])
    gap_sources = collections.Counter(dm for r in disc if own not in r["named"] and len(r["named"]) > 0 for dm in r["cited_domains"])
    result = {
        "generated_at": now_iso(), "brand": own, "domain": brand.get("domain"),
        "engines": sorted({r["engine"] for r in rows}),
        "prompts": len(prompts), "answers_collected": len(rows),
        "metrics": {"discovery": metrics(disc, own), "by_engine": by("engine"), "by_type": by("type"),
                    "by_words": by("words"), "by_stage": by("stage")},
        "reasons": dict(collections.Counter(r["reason"] for r in disc if r["reason"])),
        "needs_reading": sum(1 for r in disc if r["recommended"] is None),
        "gaps": [{"engine": r["engine"], "id": r["id"], "prompt": r["prompt"], "named": r["named"]}
                 for r in disc if own not in r["named"] and r["named"]],
        "up_for_grabs": [{"engine": r["engine"], "id": r["id"], "prompt": r["prompt"]}
                         for r in disc if r["recommended"] == [] or (r["recommended"] is None and not r["named"])],
        "top_cited_domains": cited.most_common(25),
        "gap_cited_domains": gap_sources.most_common(15),
        "answers": rows,
    }
    write_json(out, result)
    m = result["metrics"]["discovery"]
    print(f"{own}: {len(disc)} discovery answers across {', '.join(result['engines']) or 'no engines'}")
    print(f"  mentioned {m['mention_rate']}, own site cited {m['citation_rate']}, "
          f"recommended {m['recommend_rate']} ({m['recommendations_filled']} read), first place {m['first_place']}")
    print(f"  mentions by brand: {m['mentions_by_brand']}")
    if result["needs_reading"]:
        print(f"  {result['needs_reading']} answers still need their 'recommended' list filled in {out}")
    print(f"Wrote {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("pack")
    p1.add_argument("dir")
    p2 = sub.add_parser("score")
    p2.add_argument("dir")
    p2.add_argument("--answers")
    p2.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "pack":
        cmd_pack(a.dir)
    else:
        cmd_score(a.dir, a.answers, a.out)


if __name__ == "__main__":
    main()
