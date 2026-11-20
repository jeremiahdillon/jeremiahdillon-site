#!/usr/bin/env python3
"""Pre-push checks for jeremiahdillon.com. Python 3 standard library only.

    python3 tools/check.py

Exits non-zero if anything is wrong. It checks that:
  1. every JSON-LD block on every page parses as JSON;
  2. the homepage FAQ shown on the page matches the FAQPage JSON-LD;
  3. every essay folder is listed everywhere it must be: /writing/ visible
     list and Blog schema (same newest-first order), the homepage's three
     latest, and sitemap.xml;
  3b. each essay's identity fields (canonical, og:url, images, BlogPosting
     @id/url/mainEntityOfPage, breadcrumb) point at its own folder, and its
     <head> mentions no other essay's slug (catches copy-from-template slips);
  3c. every page links its Markdown version with rel="alternate";
  3d. no email address is published: no JSON-LD "email" key at any depth, and
     no mailto: link or email-like string in the pages, the generated
     Markdown, llms.txt or sitemap.xml;
  4. every relative href/src on every page points at a file that exists;
  5. the generated Markdown files and llms.txt are up to date (tools/md.py);
  6. site.js and writing/article.js parse (if `node` is installed).
See README.md for what each of these protects.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import md  # noqa: E402  (tools/md.py)

problems = []


def fail(msg):
    problems.append(msg)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


PAGES = ["index.html", "writing/index.html"] + sorted(
    os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "writing", "*", "index.html")))
SLUGS = [p.split("/")[1] for p in PAGES[2:]]

# 1. JSON-LD parses -----------------------------------------------------------
LD = re.compile(r'<script\b[^>]*\btype=["\']application/ld\+json["\'][^>]*>(.*?)</script\s*>', re.S | re.I)
ld_cache = {}
for page in PAGES:
    blocks = []
    for i, raw in enumerate(LD.findall(read(page))):
        try:
            blocks.append(json.loads(raw))
        except ValueError as e:
            fail(f"{page}: JSON-LD block {i + 1} is not valid JSON ({e})")
    ld_cache[page] = blocks

# 2. FAQ text == FAQPage schema ----------------------------------------------
home = read("index.html")
faq_schema = next((b for b in ld_cache["index.html"] if b.get("@type") == "FAQPage"), None)
visible = re.findall(r'<summary\s*>(.*?)</summary\s*>\s*<p class="faq-answer"\s*>(.*?)</p\s*>', home, re.S)
unesc = lambda s: re.sub(r"\s+", " ", s.replace("&#39;", "'").replace("&amp;", "&")).strip()
if not faq_schema:
    fail("index.html: no FAQPage JSON-LD block")
else:
    schema_qa = [(q["name"], q["acceptedAnswer"]["text"]) for q in faq_schema["mainEntity"]]
    vis_qa = [(unesc(q), unesc(a)) for q, a in visible]
    if schema_qa != vis_qa:
        fail("index.html: visible FAQ and FAQPage JSON-LD differ (questions, answers or order)")

# 3. Essays listed everywhere, same order ------------------------------------
windex = read("writing/index.html")
listed = re.findall(r'class="essay-title-link"\s+href="([^"/]+)/"', windex)
if sorted(listed) != sorted(SLUGS):
    fail(f"writing/index.html list vs essay folders: missing {sorted(set(SLUGS) - set(listed))}, "
         f"extra {sorted(set(listed) - set(SLUGS))}")
blog = next((g for b in ld_cache["writing/index.html"] for g in b.get("@graph", []) if g.get("@type") == "Blog"), None)
schema_order = []
for i, post in enumerate((blog or {}).get("blogPost", [])):
    m = re.search(r"/writing/([^/]+)/", str(post.get("@id", "")))
    if not m:
        fail(f"writing/index.html: Blog JSON-LD blogPost #{i + 1} has no @id like …/writing/<slug>/#article")
        continue
    schema_order.append(m.group(1))
if schema_order != listed:
    fail("writing/index.html: Blog JSON-LD blogPost order/list differs from the visible essay list")
home_latest = re.findall(r'class="essay-title-link"\s+href="writing/([^"/]+)/"', home)
if home_latest != listed[:3]:
    fail(f"index.html: homepage should list the 3 newest essays {listed[:3]}, found {home_latest}")
sitemap = read("sitemap.xml")
for slug in SLUGS:
    if f"https://jeremiahdillon.com/writing/{slug}/" not in sitemap:
        fail(f"sitemap.xml: missing /writing/{slug}/")

# 3b. Each essay's identity fields point at its own folder ------------------
def head_of(html):
    return html.split("</head>", 1)[0]


def meta_content(html, attr, name):
    m = re.search(r'<meta\s+' + attr + r'="' + re.escape(name) + r'"\s+content="([^"]*)"', html)
    return m.group(1) if m else None


for page, slug in zip(PAGES[2:], SLUGS):
    html = read(page)
    head = head_of(html)
    own = f"/writing/{slug}/"
    fields = {}
    m = re.search(r'<link rel="canonical" href="([^"]*)"', head)
    fields["canonical"] = m.group(1) if m else None
    fields["og:url"] = meta_content(head, "property", "og:url")
    fields["og:image"] = meta_content(head, "property", "og:image")
    fields["twitter:image"] = meta_content(head, "name", "twitter:image")
    for b in ld_cache[page]:
        if b.get("@type") == "BlogPosting":
            for k in ("@id", "url", "mainEntityOfPage", "image"):
                fields[f"BlogPosting {k}"] = b.get(k)
        if b.get("@type") == "BreadcrumbList":
            items = b.get("itemListElement", [])
            fields["breadcrumb item 3"] = items[2].get("item") if len(items) > 2 else None
    for k in ("canonical", "og:url", "BlogPosting @id"):
        if not fields.get(k):
            fail(f"{page}: missing {k}")
    for k, v in fields.items():
        if v and own not in str(v):
            fail(f"{page}: {k} does not point at {own} ({v})")
    for other in SLUGS:
        if other != slug and f"/writing/{other}/" in head:
            fail(f"{page}: <head> still mentions another essay's URL /writing/{other}/ (copied from a template?)")

# 3c. Markdown alternate link ------------------------------------------------
for page in PAGES:
    if not re.search(r'<link rel="alternate" type="text/markdown" href="index\.md">', read(page)):
        fail(f'{page}: missing <link rel="alternate" type="text/markdown" href="index.md">')

# 3d. No email address is published ----------------------------------------
# Deliberate: the site must never publish an email address (one was removed
# from the homepage JSON-LD and scrubbed from history). Text files only.
def has_email_key(node):
    if isinstance(node, dict):
        return any(k == "email" or has_email_key(v) for k, v in node.items())
    if isinstance(node, list):
        return any(has_email_key(v) for v in node)
    return False


for page in PAGES:
    if any(has_email_key(b) for b in ld_cache[page]):
        fail(f"{page}: JSON-LD has an \"email\" property; the site must not publish an email address")
EMAILISH = re.compile(r"mailto:|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
published = PAGES + [p[:-len("index.html")] + "index.md" for p in PAGES] + ["llms.txt", "sitemap.xml"]
for rel in published:
    if os.path.exists(os.path.join(ROOT, rel)):
        m = EMAILISH.search(read(rel))
        if m:
            fail(f"{rel}: contains an email address or mailto: link ({m.group(0)[:3]}…); the site must not publish one")

# 4. Relative links resolve ---------------------------------------------------
REF = re.compile(r'(?:href|src|poster)="([^"]+)"')
for page in PAGES:
    base = os.path.dirname(os.path.join(ROOT, page))
    for ref in REF.findall(read(page)):
        u = urlparse(ref)
        if u.scheme or ref.startswith(("#", "//", "mailto:")):
            continue
        path = u.path
        if not path:
            continue
        target = os.path.join(ROOT, path.lstrip("/")) if path.startswith("/") else os.path.normpath(os.path.join(base, path))
        if path.startswith("/_vercel/"):
            continue  # injected by Vercel at deploy time
        if os.path.isdir(target):
            target = os.path.join(target, "index.html")
        if not os.path.exists(target):
            fail(f"{page}: broken relative link {ref}")

# 5. Generated Markdown is current -------------------------------------------
for path, text in md.outputs().items():
    try:
        with open(path, encoding="utf-8") as f:
            current = f.read()
    except FileNotFoundError:
        current = None
    if current != text:
        fail(f"{os.path.relpath(path, ROOT)} is out of date: run python3 tools/md.py")

# 6. JS parses ----------------------------------------------------------------
if shutil.which("node"):
    for js in ("site.js", "writing/article.js"):
        r = subprocess.run(["node", "--check", os.path.join(ROOT, js)], capture_output=True, text=True)
        if r.returncode:
            fail(f"{js}: syntax error\n    " + "\n    ".join((r.stderr or "").strip().splitlines()[:6]))
else:
    print("note: node not found; skipped the JS syntax check")

if problems:
    print("FAILED:\n  " + "\n  ".join(problems))
    sys.exit(1)
print(f"All checks passed ({len(PAGES)} pages, {len(SLUGS)} essays).")
