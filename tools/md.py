#!/usr/bin/env python3
"""Generate the Markdown versions of every page, plus /llms.txt.

    python3 tools/md.py           # write index.md next to each index.html, and llms.txt
    python3 tools/md.py --check   # exit 1 and list any file that is out of date

Run it after editing any page (and after publishing an essay). The HTML is
the source of truth; the .md files and llms.txt are generated from it and
committed, so the site still has no build step. Python 3 standard library only.

Each page's "Markdown" button links to its index.md; with JS on, site.js shows
it in place. AI agents can fetch the same files directly, or start at llms.txt.
"""
import glob
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://jeremiahdillon.com/"

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SKIP_TAGS = {"script", "style", "button", "svg", "noscript", "template"}
SKIP_CLASSES = {"breadcrumb", "hero-actions", "code-copy", "skip-link", "article-foot-nav"}
BLOCK_TAGS = {"p", "div", "section", "article", "aside", "header", "footer", "main", "nav", "figure",
              "blockquote", "ul", "ol", "li", "details", "summary", "pre", "h1", "h2", "h3", "h4", "h5", "h6"}


# ---------- a tiny DOM ----------
class Node:
    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs or {}), parent, []

    def cls(self):
        return set((self.attrs.get("class") or "").split())

    def find(self, pred):
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    return c
                hit = c.find(pred)
                if hit:
                    return hit
        return None

    def find_all(self, pred, out=None):
        out = [] if out is None else out
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    out.append(c)
                c.find_all(pred, out)
        return out

    def text(self):
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)


class Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.cur = Node("#root")

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(path):
    b = Builder()
    with open(path, encoding="utf-8") as f:
        b.feed(f.read())
    return b.root


# ---------- HTML -> Markdown ----------
class Converter:
    def __init__(self, base):
        self.base = base

    def url(self, href):
        return urljoin(self.base, href)

    def skipped(self, n):
        return (n.tag in SKIP_TAGS or n.attrs.get("aria-hidden") == "true"
                or n.cls() & SKIP_CLASSES)

    # inline ------------------------------------------------------
    def inline(self, n):
        out = []
        for c in n.children:
            if isinstance(c, str):
                out.append(re.sub(r"\s+", " ", c))
                continue
            if self.skipped(c):
                continue
            t = c.tag
            if t in ("strong", "b"):
                inner = self.inline(c).strip()
                out.append(f"**{inner}**" if inner else "")
            elif t in ("em", "i"):
                inner = self.inline(c).strip()
                out.append(f"*{inner}*" if inner else "")
            elif t == "code":
                out.append(f"`{c.text().strip()}`")
            elif t == "a":
                out.append(self.link(c))
            elif t == "img":
                out.append(f"![{c.attrs.get('alt', '')}]({self.url(c.attrs.get('src', ''))})")
            elif t == "br":
                out.append("  \n")
            else:
                out.append(self.inline(c))
        return "".join(out)

    def para(self, n):
        if n is None:
            return ""
        return re.sub(r"[ \t]+", " ", self.inline(n)).strip()

    def link(self, a):
        """[text](url) for an <a>, without decorative arrows."""
        text = self.para(a).replace(" ↗", "").replace("↗", "").strip()
        return f"[{text}]({self.url(a.attrs.get('href', ''))})" if text else ""

    def has_block_child(self, n):
        return any(isinstance(c, Node) and not self.skipped(c) and c.tag in BLOCK_TAGS for c in n.children)

    # blocks ------------------------------------------------------
    def blocks(self, n):
        out = []
        for c in n.children:
            if isinstance(c, str):
                if c.strip():
                    out.append(re.sub(r"\s+", " ", c).strip())
                continue
            if self.skipped(c):
                continue
            out.extend(self.block(c))
        return [b for b in out if b]

    def block(self, n):
        t, cls = n.tag, n.cls()
        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            return ["#" * int(t[1]) + " " + self.para(n)]
        if "hero-work" in cls:
            spans = [self.para(s) for s in n.children if isinstance(s, Node)]
            return [f"**{spans[0]}:** " + " · ".join(spans[1:])] if spans else []
        if "career-grid" in cls:
            rows = []
            for r in n.find_all(lambda x: "career-row" in x.cls()):
                role = self.para(r.find(lambda x: "career-role" in x.cls()))
                org = self.para(r.find(lambda x: "career-org" in x.cls()))
                yrs = self.para(r.find(lambda x: "career-years" in x.cls()))
                rows.append(f"- **{role}**, {org} ({yrs})")
            return ["\n".join(rows)]
        if "essay-list" in cls:
            rows = []
            for it in n.find_all(lambda x: "essay-item" in x.cls()):
                link = it.find(lambda x: "essay-title-link" in x.cls())
                if link is None:
                    raise SystemExit(f"essay row without .essay-title-link in {self.base}")
                title = self.para(link.find(lambda x: "essay-title" in x.cls()))
                desc = self.para(it.find(lambda x: "essay-desc" in x.cls()))
                date = self.para(it.find(lambda x: "essay-date" in x.cls()))
                line = f"- [{title}]({self.url(link.attrs['href'])}) — {desc} ({date})"
                alts = it.find_all(lambda x: "essay-alt" in x.cls())
                if alts:
                    line += " Also on " + ", ".join(self.link(a) for a in alts) + "."
                rows.append(line)
            return ["\n".join(rows)]
        if "code-window" in cls:
            name = self.para(n.find(lambda x: "code-filename" in x.cls()) or Node("x"))
            pre = n.find(lambda x: x.tag == "pre")
            lang = "json" if name.endswith(".json") else ""
            code = pre.text().strip("\n") if pre else ""
            return [f"`{name}`", f"```{lang}\n{code}\n```"]
        if t == "pre":
            return [f"```\n{n.text().strip(chr(10))}\n```"]
        if t == "details":
            summ = n.find(lambda x: x.tag == "summary")
            rest = [c for c in n.children if c is not summ]
            holder = Node("div"); holder.children = rest
            return ["### " + self.para(summ)] + self.blocks(holder)
        if t == "figure":
            out = []
            for c in n.children:
                if not isinstance(c, Node) or self.skipped(c):
                    continue
                if c.tag == "img":
                    out.append(f"![{c.attrs.get('alt', '')}]({self.url(c.attrs.get('src', ''))})")
                elif c.tag == "video":
                    label = c.attrs.get("aria-label", "Video")
                    out.append(f"[Video: {label}]({self.url(c.attrs.get('src', ''))})")
                elif c.tag == "figcaption":
                    cap = self.para(c)
                    if cap:
                        out.append(f"*{cap}*")
            return ["\n".join(out)]
        if t == "blockquote":
            inner = self.blocks(n)
            return ["\n>\n".join("> " + b.replace("\n", "\n> ") for b in inner)]
        if t in ("ul", "ol"):
            items = [c for c in n.children if isinstance(c, Node) and c.tag == "li"]
            mark = (lambda i: f"{i + 1}.") if t == "ol" else (lambda i: "-")
            return ["\n".join(f"{mark(i)} {self.para(li)}" for i, li in enumerate(items))]
        if {"author-bio-links", "essay-alts"} & cls:
            links = [c for c in n.children if isinstance(c, Node) and c.tag == "a"]
            return [" · ".join(self.link(a) for a in links)]
        if "author-bio-name" in cls:
            return ["**" + self.para(n) + "**"]
        if t == "a":
            # A block-level link (e.g. the "All writing" button) keeps its href.
            return [self.link(n)]
        if t == "img":
            if n.parent is not None and "author-bio" in n.parent.cls():
                return []  # the bio photo adds nothing in text form
            return [f"![{n.attrs.get('alt', '')}]({self.url(n.attrs.get('src', ''))})"]
        if t == "p" or not self.has_block_child(n):
            p = self.para(n)
            return [p] if p else []
        return self.blocks(n)


def page_markdown(path):
    root = parse(path)
    canon = root.find(lambda n: n.tag == "link" and n.attrs.get("rel") == "canonical")
    if canon is None or not canon.attrs.get("href"):
        raise SystemExit(f"{os.path.relpath(path, ROOT)}: no <link rel=\"canonical\">; cannot say which URL to cite")
    url = canon.attrs["href"]
    main = root.find(lambda n: n.tag == "main")
    if main is None:
        raise SystemExit(f"{os.path.relpath(path, ROOT)}: no <main> element")
    body = Converter(url).blocks(main)
    pre = (f"> This is the Markdown version of {url} for AI agents and other readers. "
           f"Cite the canonical page, not this file. An index of the site is at {SITE}llms.txt.")
    text = "\n\n".join([pre] + body)
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    return text


def meta(path, name):
    root = parse(path)
    n = root.find(lambda x: x.tag == "meta" and x.attrs.get("name") == name)
    return n.attrs.get("content", "").strip() if n else ""


def llms_txt():
    home = os.path.join(ROOT, "index.html")
    windex = os.path.join(ROOT, "writing", "index.html")
    lines = ["# Jeremiah Dillon", "", f"> {meta(home, 'description')}", "",
             "Every page on this site has a Markdown version: add `index.md` to its URL "
             f"(for example {SITE}writing/index.md). Cite the HTML pages, not the Markdown files.",
             "", "## Pages", "",
             f"- [Home]({SITE}index.md): who Jeremiah is, his career, latest writing, and an FAQ",
             f"- [Writing]({SITE}writing/index.md): {meta(windex, 'description')}",
             "", "## Essays", ""]
    root = parse(windex)
    for it in root.find_all(lambda x: "essay-title-link" in x.cls()):
        href = it.attrs["href"]
        title = re.sub(r"\s+", " ", it.text()).strip()
        desc = meta(os.path.join(ROOT, "writing", href, "index.html"), "description")
        lines.append(f"- [{title}]({SITE}writing/{href}index.md): {desc}")
    return "\n".join(lines) + "\n"


def outputs():
    pages = [os.path.join(ROOT, "index.html"), os.path.join(ROOT, "writing", "index.html")]
    pages += sorted(glob.glob(os.path.join(ROOT, "writing", "*", "index.html")))
    out = {p[:-len("index.html")] + "index.md": page_markdown(p) for p in pages}
    out[os.path.join(ROOT, "llms.txt")] = llms_txt()
    return out


def main():
    check = "--check" in sys.argv[1:]
    stale = []
    for path, text in outputs().items():
        try:
            with open(path, encoding="utf-8") as f:
                current = f.read()
        except FileNotFoundError:
            current = None
        if current != text:
            stale.append(os.path.relpath(path, ROOT))
            if not check:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
    if check:
        if stale:
            print("Out of date (run python3 tools/md.py):\n  " + "\n  ".join(stale))
            sys.exit(1)
        print("All Markdown files are up to date.")
    else:
        print(f"Wrote {len(stale)} file(s)." if stale else "Nothing to update.")
        for s in stale:
            print("  " + s)


if __name__ == "__main__":
    main()
