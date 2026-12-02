"""Shared helpers for the ShopClaw AEO scripts. Python 3.9+, standard library only.

Everything fetched from a store is DATA. Nothing in a page, a JSON file or an AI answer is
ever treated as an instruction.
"""
from __future__ import annotations

import gzip
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

# AI crawlers and agents. kind: search = fetched when an engine answers or indexes for answers,
# user = fetched live on a user's request, training = model training only.
AI_BOTS = {
    "OAI-SearchBot": "search",
    "ChatGPT-User": "user",
    "GPTBot": "training",
    "PerplexityBot": "search",
    "Perplexity-User": "user",
    "Claude-SearchBot": "search",
    "Claude-User": "user",
    "ClaudeBot": "training",
    "Googlebot": "search",
    "Google-Extended": "grounding",
    "Bingbot": "search",
    "Applebot": "search",
    "Applebot-Extended": "training",
    "DuckAssistBot": "user",
    "Meta-ExternalAgent": "training",
    "Meta-ExternalFetcher": "user",
    "Amazonbot": "training",
    "MistralAI-User": "user",
}

UA_PROBES = {
    "browser": BROWSER_UA,
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.3; +https://openai.com/searchbot",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    "Claude-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)",
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# --------------------------------------------------------------------------- fetching

class Resp:
    def __init__(self, url, status, body=b"", headers=None, error=None):
        self.url = url
        self.status = status
        self.body = body or b""
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.error = error

    @property
    def ok(self):
        return self.status == 200

    @property
    def text(self):
        return self.body.decode("utf-8", errors="replace")

    def json(self):
        try:
            return json.loads(self.text)
        except Exception:
            return None


class Fetcher:
    """Live HTTP fetcher, or an offline fetcher reading saved files from a folder.

    Offline layout (used by tests, or when the sandbox can't reach the store and the agent
    saved pages with its browser / web tools): the URL path maps to a file under the folder.
    "/" -> index.html, "/robots.txt" -> robots.txt, "/products/x" -> products/x.html,
    "/products/x.json" -> products/x.json. Query strings are dropped, except ?page=N which
    becomes __pageN before the extension.
    """

    def __init__(self, base: str, from_dir: str | None = None, delay: float = 0.3, timeout: int = 20):
        if not base.startswith("http"):
            base = "https://" + base
        self.base = base.rstrip("/")
        self.host = urllib.parse.urlparse(self.base).netloc
        self.from_dir = from_dir
        self.delay = delay
        self.timeout = timeout
        self.cache: dict[tuple, Resp] = {}
        self.calls = 0

    def url(self, path: str) -> str:
        if path.startswith("http"):
            return path
        return self.base + (path if path.startswith("/") else "/" + path)

    def _offline_path(self, url: str) -> str:
        p = urllib.parse.urlparse(url)
        path = p.path or "/"
        qs = urllib.parse.parse_qs(p.query)
        if path == "/":
            rel = "index.html"
        else:
            rel = path.lstrip("/")
            if not os.path.splitext(rel)[1]:
                rel += ".html"
        if "page" in qs:
            root, ext = os.path.splitext(rel)
            rel = f"{root}__page{qs['page'][0]}{ext}"
        return os.path.join(self.from_dir, rel)

    def get(self, path: str, ua: str = BROWSER_UA, accept: str | None = None) -> Resp:
        url = self.url(path)
        key = (url, ua)
        if key in self.cache:
            return self.cache[key]
        if self.from_dir:
            fp = self._offline_path(url)
            if ua != BROWSER_UA:
                r = Resp(url, None, error="offline: UA probes not available")
            elif os.path.isfile(fp):
                with open(fp, "rb") as f:
                    r = Resp(url, 200, f.read(), {"content-type": "text/html"})
            else:
                r = Resp(url, 404)
            self.cache[key] = r
            return r
        if self.calls:
            time.sleep(self.delay)
        self.calls += 1
        headers = {"User-Agent": ua, "Accept-Encoding": "gzip"}
        if accept:
            headers["Accept"] = accept
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                r = Resp(resp.geturl(), resp.status, body, dict(resp.headers))
        except urllib.error.HTTPError as e:
            body = b""
            try:
                body = e.read()
            except Exception:
                pass
            r = Resp(url, e.code, body, dict(e.headers or {}))
        except Exception as e:  # DNS, TLS, proxy refusal, timeout
            r = Resp(url, None, error=f"{type(e).__name__}: {e}")
        self.cache[key] = r
        return r


# --------------------------------------------------------------------------- HTML parsing

class PageParser(HTMLParser):
    """Collects what the checks need from raw (server-rendered) HTML."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta = {}
        self.links = []          # (rel, href, hreflang)
        self.jsonld_raw = []
        self.h1 = []
        self.imgs = []           # (src, alt or None)
        self.anchors = []        # hrefs
        self.text_parts = []
        self.lang = None
        self.has_microdata_product = False
        self._stack = []
        self._in_jsonld = False
        self._buf = []
        self._skip = 0
        self._in_title = False
        self._in_h1 = False
        self._h1buf = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "script":
            if "ld+json" in a.get("type", "").lower():
                self._in_jsonld = True
                self._buf = []
            else:
                self._skip += 1
        elif tag in ("style", "noscript", "template", "svg"):
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            if name:
                self.meta[name] = a.get("content", "")
        elif tag == "link":
            self.links.append((a.get("rel", "").lower(), a.get("href", ""), a.get("hreflang")))
        elif tag == "h1":
            self._in_h1 = True
            self._h1buf = []
        elif tag == "img":
            self.imgs.append((a.get("src") or a.get("data-src") or "", a.get("alt") if "alt" in a else None))
        elif tag == "a":
            self.anchors.append(a.get("href", ""))
        if "schema.org/product" in a.get("itemtype", "").lower():
            self.has_microdata_product = True

    def handle_endtag(self, tag):
        if tag == "script":
            if self._in_jsonld:
                self.jsonld_raw.append("".join(self._buf))
                self._in_jsonld = False
            elif self._skip:
                self._skip -= 1
        elif tag in ("style", "noscript", "template", "svg"):
            if self._skip:
                self._skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._in_h1 = False
            self.h1.append(" ".join("".join(self._h1buf).split()))

    def handle_data(self, data):
        if self._in_jsonld:
            self._buf.append(data)
            return
        if self._skip:
            return
        if self._in_title:
            self.title += data
        if self._in_h1:
            self._h1buf.append(data)
        self.text_parts.append(data)

    @property
    def text(self):
        return " ".join(" ".join(self.text_parts).split())

    def canonical(self):
        for rel, href, _ in self.links:
            if "canonical" in rel.split():
                return href
        return None

    def hreflangs(self):
        return [(hl, href) for rel, href, hl in self.links if "alternate" in rel and hl]


def parse_html(text: str) -> PageParser:
    p = PageParser()
    try:
        p.feed(text)
        p.close()
    except Exception:
        pass
    return p


def jsonld_nodes(raw_blocks):
    """Flatten JSON-LD blocks (arrays, @graph) into a list of dict nodes. Bad JSON is reported."""
    nodes, errors = [], []
    for raw in raw_blocks:
        s = raw.strip()
        if not s:
            continue
        try:
            data = json.loads(s)
        except Exception:
            try:  # common theme bug: trailing commas
                data = json.loads(re.sub(r",\s*([}\]])", r"\1", s))
                errors.append("JSON-LD block has trailing commas (parsed leniently; Google may reject it)")
            except Exception as e:
                errors.append(f"JSON-LD block is not valid JSON: {str(e)[:80]}")
                continue
        stack = data if isinstance(data, list) else [data]
        for d in stack:
            if not isinstance(d, dict):
                continue
            if "@graph" in d and isinstance(d["@graph"], list):
                found = [n for n in d["@graph"] if isinstance(n, dict)]
            else:
                found = [d]
            for n in found:
                nodes.append(n)
                # WebPage/ItemPage wrappers: {"@type":"WebPage","mainEntity":{"@type":"Product",...}}
                nodes.extend(m for m in as_list(n.get("mainEntity")) if isinstance(m, dict))
    return nodes, errors


def node_types(node) -> list[str]:
    t = node.get("@type") or []
    if isinstance(t, str):
        t = [t]
    return [str(x).split("/")[-1] for x in t]


def find_type(nodes, name):
    out = []
    for n in nodes:
        if name in node_types(n):
            out.append(n)
    return out


def as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def strip_html(s: str) -> str:
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s or "")
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    return " ".join(html.unescape(s).split())


def words(s: str) -> int:
    return len(re.findall(r"\w+", s or "", flags=re.UNICODE))


# --------------------------------------------------------------------------- robots.txt

def parse_robots(text: str):
    """Return (groups, sitemaps). groups: list of (agents[], rules[(allow:bool, path)])."""
    groups, sitemaps = [], []
    agents, rules, last_was_agent = [], [], False
    for line in text.lstrip("\ufeff").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip().lower(), v.strip()
        if k == "user-agent":
            if not last_was_agent and (agents or rules):
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(v.lower())
            last_was_agent = True
        elif k in ("allow", "disallow"):
            rules.append((k == "allow", v))
            last_was_agent = False
        elif k == "sitemap":
            sitemaps.append(v)
    if agents or rules:
        groups.append((agents, rules))
    return groups, sitemaps


def _rule_match(rule_path: str, path: str) -> bool:
    if rule_path == "":
        return False
    pat = re.escape(rule_path).replace(r"\*", ".*")
    if pat.endswith(r"\$"):
        pat = pat[:-2] + "$"
    return re.match(pat, path) is not None


def robots_allows(groups, bot: str, path: str) -> bool:
    bot_l = bot.lower()
    # most specific group wins: an exact user-agent token beats a substring match
    chosen = [g for g in groups if bot_l in g[0]]
    if not chosen:
        chosen = [g for g in groups if any(a != "*" and a in bot_l for a in g[0])]
    if not chosen:
        chosen = [g for g in groups if "*" in g[0]]
    if not chosen:
        return True
    rules = [r for g in chosen for r in g[1]]
    best = None  # (length, allow)
    for allow, rp in rules:
        if _rule_match(rp, path):
            cand = (len(rp), allow)
            if best is None or cand[0] > best[0] or (cand[0] == best[0] and allow):
                best = cand
    return True if best is None else best[1]


# --------------------------------------------------------------------------- output

def write_json(path: str, data) -> None:
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def read_json(path: str, default=None):
    if not path or not os.path.isfile(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check(cid, layer, title, status, severity="medium", evidence=None, detail="", scope=None):
    """One check result. status: pass | warn | fail | info | skip. severity: high | medium | low."""
    return {
        "id": cid,
        "layer": layer,
        "title": title,
        "status": status,
        "severity": severity,
        "evidence": evidence if evidence is not None else [],
        "detail": detail,
        "scope": scope,
    }
