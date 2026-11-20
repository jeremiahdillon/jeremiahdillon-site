#!/usr/bin/env python3
"""Pre-push checks for jeremiahdillon.com. Python 3 standard library only.

    python3 tools/check.py

Exits non-zero if anything is wrong. It checks that:
  1. every JSON-LD block on every page parses as JSON;
  2. the homepage FAQ shown on the page matches the FAQPage JSON-LD;
  3. every essay folder is listed everywhere it must be, in the same
     newest-first order: /writing/ visible list, /writing/ Blog schema,
     the homepage's three latest, and sitemap.xml;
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
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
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
visible = re.findall(r'<summary>(.*?)</summary>\s*<p class="faq-answer">(.*?)</p>', home, re.S)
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
schema_order = [re.search(r"/writing/([^/]+)/", p["@id"]).group(1) for p in (blog or {}).get("blogPost", [])]
if schema_order != listed:
    fail("writing/index.html: Blog JSON-LD blogPost order/list differs from the visible essay list")
home_latest = re.findall(r'class="essay-title-link"\s+href="writing/([^"/]+)/"', home)
if home_latest != listed[:3]:
    fail(f"index.html: homepage should list the 3 newest essays {listed[:3]}, found {home_latest}")
sitemap = read("sitemap.xml")
for slug in SLUGS:
    if f"https://jeremiahdillon.com/writing/{slug}/" not in sitemap:
        fail(f"sitemap.xml: missing /writing/{slug}/")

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
            fail(f"{js}: {r.stderr.strip().splitlines()[0] if r.stderr else 'syntax error'}")
else:
    print("note: node not found; skipped the JS syntax check")

if problems:
    print("FAILED:\n  " + "\n  ".join(problems))
    sys.exit(1)
print(f"All checks passed ({len(PAGES)} pages, {len(SLUGS)} essays).")
