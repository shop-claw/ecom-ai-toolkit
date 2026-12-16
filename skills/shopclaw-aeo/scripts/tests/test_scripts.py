#!/usr/bin/env python3
"""End-to-end test of the ShopClaw AEO scripts on an offline fixture store. Run:
    python3 -I skills/shopclaw-aeo/scripts/tests/test_scripts.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.dirname(HERE)
FX = os.path.join(HERE, "fixtures")


def run(*args):
    r = subprocess.run([sys.executable, "-I", *args], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout
    return r.stdout


def checks(path):
    return {c["id"]: c for c in json.load(open(path))["checks"]}


def main():
    tmp = tempfile.mkdtemp()
    aeo = os.path.join(tmp, "aeo")
    os.makedirs(aeo)
    for name in ("brand.json", "prompts.md"):
        shutil.copy(os.path.join(FX, "aeo", name), aeo)
    shutil.copytree(os.path.join(FX, "aeo", "answers"), os.path.join(aeo, "answers"))

    site = os.path.join(aeo, "site-2026-01-01.json")
    run(os.path.join(S, "aeo_site_audit.py"), "wandshop.test", "--from-dir", os.path.join(FX, "store"), "--out", site)
    c = checks(site)
    assert c["A1"]["status"] == "fail", "PerplexityBot blocked on /collections/ must fail A1"
    assert c["A1b"]["status"] == "info", "training bot block is a policy choice"
    assert c["G1"]["status"] == "pass" and c["G2"]["status"] == "warn", "default agents.md detected"
    assert c["G3"]["status"] == "pass", "UCP profile parsed"
    assert c["S8"]["status"] == "fail", "JSON-LD 29.00 vs live 35/45 must fail"
    assert c["S3g"]["status"] == "fail", "barcode in Shopify, missing in JSON-LD"
    assert c["S0"]["status"] == "fail", "trailing comma JSON-LD flagged"
    assert c["A5"]["status"] == "fail", "noindex product"
    assert c["C5"]["status"] == "fail" and "refund" in c["C5"]["evidence"][0], "missing refund policy listed first"

    cat = os.path.join(aeo, "catalog-2026-01-01.json")
    run(os.path.join(S, "aeo_catalog_audit.py"), "--public", "wandshop.test", "--from-dir", os.path.join(FX, "store"), "--out", cat)
    k = checks(cat)
    assert k["K1"]["status"] == "skip", "GTIN coverage needs admin export"
    assert k["K3"]["status"] == "fail"

    # admin export path (GraphQL edges shape)
    admin = [{"handle": "a", "title": "Safety Glasses Clear", "status": "ACTIVE", "vendor": "3M", "productType": "Eyewear",
              "category": {"fullName": "Apparel > Safety Glasses"}, "descriptionHtml": "<p>" + "Impact rated ANSI Z87.1 lens. " * 15 + "</p>",
              "seo": {"title": "t", "description": "d"}, "options": [{"name": "Color"}],
              "variants": {"edges": [{"node": {"sku": "X1", "barcode": "051131000000", "price": "9.99"}}]},
              "media": {"nodes": [{"alt": "glasses"}]}},
             {"handle": "b", "title": "Hard Hat", "status": "DRAFT", "vendor": "", "productType": "", "category": None,
              "descriptionHtml": "", "variants": {"nodes": []}, "media": {"nodes": []}}]
    ap = os.path.join(tmp, "admin.json")
    json.dump({"data": {"products": {"edges": [{"node": p} for p in admin]}}}, open(ap, "w"))
    cat2 = os.path.join(tmp, "cat-admin.json")
    run(os.path.join(S, "aeo_catalog_audit.py"), "--admin", ap, "--out", cat2)
    k2 = checks(cat2)
    assert k2["K1"]["status"] == "pass" and k2["K2"]["status"] == "pass" and k2["K6"]["status"] == "pass"
    assert json.load(open(cat2))["summary"]["draft_or_archived"] == 1

    run(os.path.join(S, "aeo_answers.py"), "pack", aeo)
    assert os.path.exists(os.path.join(aeo, "paste-pack.md"))
    run(os.path.join(S, "aeo_answers.py"), "score", aeo)
    v = json.load(open(os.path.join(aeo, "visibility.json")))
    assert v["answers_collected"] == 4, "empty perplexity/p02 must not count"
    p01 = [r for r in v["answers"] if r["engine"] == "chatgpt" and r["id"] == "p01"][0]
    assert p01["named"] == ["Wizard Supply Co", "Wand Shop"] and p01["own_cited"]
    for r in v["answers"]:
        r["recommended"] = {"p01": ["Wizard Supply Co"], "p02": ["Wandmakers Guild"], "b01": ["Wand Shop"]}[r["id"]]
    json.dump(v, open(os.path.join(aeo, "visibility.json"), "w"))
    run(os.path.join(S, "aeo_answers.py"), "score", aeo)
    v = json.load(open(os.path.join(aeo, "visibility.json")))
    assert v["reasons"] == {"cited_not_picked": 1, "not_in_running": 2}, v["reasons"]

    run(os.path.join(S, "aeo_score.py"), aeo)
    sc = json.load(open(os.path.join(aeo, "scorecard.json")))
    assert 0 < sc["readiness"]["score"] < 100
    f = json.load(open(os.path.join(aeo, "findings.json")))["findings"]
    assert any(x["id"] == "V_not_in_running" for x in f)
    assert not any(x["id"] == "C1" for x in f), "C1 superseded by catalog-wide K5"

    run(os.path.join(S, "aeo_control.py"), "init", aeo)
    plan = json.load(open(os.path.join(aeo, "plan.json")))
    s8 = [t for t in plan["tasks"] if t["finding_id"] == "S8"][0]
    run(os.path.join(S, "aeo_control.py"), "set", aeo, s8["id"], "shipped", "--note", "fixed")

    fixed = os.path.join(tmp, "store2")
    shutil.copytree(os.path.join(FX, "store"), fixed)
    pp = os.path.join(fixed, "products", "elder-wand.html")
    html = open(pp).read().replace('"price":"29.00"', '"price":"35.00"').replace("},}</script>", "}}</script>")
    open(pp, "w").write(html)
    site2 = os.path.join(aeo, "site-2026-02-01.json")
    run(os.path.join(S, "aeo_site_audit.py"), "wandshop.test", "--from-dir", fixed, "--out", site2)
    run(os.path.join(S, "aeo_control.py"), "verify", aeo, "--site", site2)
    plan = json.load(open(os.path.join(aeo, "plan.json")))
    st = {t["finding_id"]: t["status"] for t in plan["tasks"]}
    assert st["S8"] == "verified" and st["S0"] == "verified", st
    assert st["A5"] == "todo"
    run(os.path.join(S, "aeo_control.py"), "export", aeo)
    assert os.path.exists(os.path.join(aeo, "queue-proposals.json"))

    # raw Admin export in the same folder must not be read as the catalog audit (flat list crashed score)
    json.dump([{"handle": "a"}], open(os.path.join(aeo, "catalog-export.json"), "w"))
    run(os.path.join(S, "aeo_score.py"), aeo)
    assert "catalog" in json.load(open(os.path.join(aeo, "scorecard.json")))["readiness"]["layers"]

    # a skipped check (offline / public run) must not turn a verified task into regressed
    plan = json.load(open(os.path.join(aeo, "plan.json")))
    k1 = [t for t in plan["tasks"] if t["finding_id"] == "K3"][0]
    k1.update(status="verified", acceptance={"check_id": "K1", "expect": "pass"})
    json.dump(plan, open(os.path.join(aeo, "plan.json"), "w"))
    run(os.path.join(S, "aeo_control.py"), "verify", aeo, "--site", site2, "--catalog", cat)
    plan = json.load(open(os.path.join(aeo, "plan.json")))
    assert [t for t in plan["tasks"] if t["id"] == k1["id"]][0]["status"] == "verified"

    # --handles count >= --products used to divide by zero
    run(os.path.join(S, "aeo_site_audit.py"), "wandshop.test", "--from-dir", os.path.join(FX, "store"),
        "--products", "1", "--handles", "elder-wand", "--out", os.path.join(tmp, "s1.json"))

    # non-UTF8 answer file does not crash scoring
    open(os.path.join(aeo, "answers", "chatgpt", "p02.md"), "wb").write("Caf\xe9 wands and Wand Shop are good picks here.".encode("latin-1"))
    run(os.path.join(S, "aeo_answers.py"), "score", aeo)

    unit_tests()
    shutil.rmtree(tmp)
    print("all tests passed")


def unit_tests():
    sys.path.insert(0, S)
    import aeo_common as c
    import aeo_site_audit as s
    # prices as themes print them
    for raw, want in (("1,299.00", 1299.0), ("1.299,00", 1299.0), ("12,50", 12.5), ("29.99", 29.99), (35, 35.0), ("USD 9.5", 9.5), ("", None)):
        assert s.num(raw) == want, (raw, s.num(raw))
    # image:loc entries in product sitemaps are not product pages
    xml = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'
           '<url><loc>https://x.test/products/a</loc><image:image><image:loc>https://cdn.shopify.com/s/files/1/1/products/a.jpg</image:loc>'
           '</image:image></url></urlset>')
    assert s.loc_list(xml) == ["https://x.test/products/a"]
    assert s.pick_spread([1, 2, 3], 0) == []
    # robots.txt with a BOM still applies the * group; exact agent group beats a substring group
    g, _ = c.parse_robots("﻿User-agent: *\nDisallow: /\n")
    assert not c.robots_allows(g, "OAI-SearchBot", "/products/")
    g, _ = c.parse_robots("User-agent: Applebot\nAllow: /\n\nUser-agent: Applebot-Extended\nDisallow: /\n")
    assert not c.robots_allows(g, "Applebot-Extended", "/") and c.robots_allows(g, "Applebot", "/")
    # JSON-LD: null @type and Product wrapped in WebPage.mainEntity
    assert c.node_types({"@type": None}) == []
    n, _ = c.jsonld_nodes(['{"@type":"WebPage","mainEntity":{"@type":"Product","name":"x"}}'])
    assert len(c.find_type(n, "Product")) == 1
    # agents.md published with the template's FILL placeholders is not "customized"

    class F:
        def get(self, path, **kw):
            body = b"# Shop\n## Shipping\n- Ships to: FILL (countries)\n## Returns\n" if path == "/agents.md" else b""
            return c.Resp(path, 200 if body else 404, body)
    out = []
    s.audit_agent(F(), out, {})
    assert [x for x in out if x["id"] == "G2"][0]["status"] == "warn"


if __name__ == "__main__":
    main()
