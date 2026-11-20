# jeremiahdillon.com

Source for [jeremiahdillon.com](https://jeremiahdillon.com): a homepage, a
`/writing/` index and essays under `/writing/<slug>/`.

- **Plain static HTML, CSS and vanilla JS.** No framework, no package manager,
  no build step. Vercel serves the repository root exactly as committed.
- **Deploying = pushing to `main`.** Every push to `main` goes live.
- **Built for machines as much as people.** The homepage's "Why?" section
  explains it: structured data (JSON-LD), an FAQ written for AI crawlers, and a
  Markdown version of every page plus `llms.txt`. Treat those as first-class
  content, not decoration.

## Quick start

```sh
python3 -m http.server 8000      # preview at http://127.0.0.1:8000
python3 tools/md.py              # regenerate Markdown + llms.txt after any page edit
python3 tools/check.py           # run all checks before committing
```

Pages use relative links and assume trailing-slash URLs (`/writing/<slug>/`),
which is how Vercel serves folders. Preview from the repo root so `/` resolves.

## Files

| Path | What it is |
|---|---|
| `index.html` | Homepage. Its own small `<style>` block holds homepage-only layout. Holds the main JSON-LD (`Person`, `WebSite`, `FAQPage`). |
| `writing/index.html` | Essay index: visible list plus `Blog` JSON-LD. Small inline `<style>`. |
| `writing/<slug>/index.html` | One essay: `BlogPosting` + `BreadcrumbList` JSON-LD, `header.jpg`, figures. |
| `site.css` | Shared design system for every page: tokens, rail/nav, footer, buttons, essay list, code window, Markdown view. |
| `site.js` | Every page: Copy buttons, theme button, Markdown ("bot") view. |
| `writing/article.css` | Essay-only styles (header, body, figures, lightbox, bio, Older/Newer, Contents rail). |
| `writing/article.js` | Essay-only behaviour: image lightbox, play-once videos, Contents rail, Older/Newer links. |
| `**/index.md`, `llms.txt` | **Generated** by `tools/md.py`. Never edit by hand. |
| `tools/md.py` | Generates the Markdown versions and `llms.txt` from the HTML. |
| `tools/check.py` | Pre-push checks (see below). |
| `vercel.json` | Only sets `Content-Type` for `.md` and `llms.txt`. |
| `.vercelignore` | Keeps `tools/`, `README.md` and `CLAUDE.md` off the live site. |
| `sitemap.xml`, `robots.txt` | Hand-maintained. Add each new essay to the sitemap. |
| `71744adfbebfc5b9ca42c7888cfa00fb.txt` | Site-ownership key file. Leave it alone. |
| `favicon.svg`, `jeremiah-dillon-photo.jpg` | Favicon (flips for dark browser tabs) and author photo. |

## Design system

The look is modelled on [opencode.ai](https://opencode.ai). OpenCode's own
fonts, logo and assets are not used.

- **Greyscale.** The only colour is in code syntax tokens and the focus ring.
  Links are told apart by underline, not colour. Hairline 1px rules, no
  shadows or gradients, about 3px corners, no entrance animations.
- **Type.** Inter for reading. JetBrains Mono (Google Fonts) for headings,
  navigation, labels, dates and metadata.
- **Colour tokens** live once, at the top of `site.css`, as
  `light-dark(<light>, <dark>)`. Use the tokens (`--text`, `--text-2`, …);
  don't hard-code colours. `--text-4` is for decorative glyphs only (brackets,
  separators). It fails contrast for real text.
- **Theme.** It follows the OS by default. The footer's theme button cycles
  System → Light → Dark, storing the choice in `localStorage.theme`, and sets
  `data-theme` on `<html>`. A one-line inline script in each page's `<head>`
  applies a saved choice before first paint.
- **Accessibility bar.** WCAG AA (4.5:1) for every readable text, in both
  themes. Visible keyboard focus. A skip link. Pages fully usable without JS.

### Layout and breakpoints

At ≥1024px `<body>` is a CSS grid, capped at 90rem and centred:

- **Rail column (left):** `.site-header` holds the logo and the main nav
  (`[1] About [2] Writing [3] Why? [↗] LinkedIn`). It is sticky at the top.
- **Content column:** holds `<main>`.
- **Footer:** `.site-footer` holds the social links, the theme and Markdown
  buttons, and the three-line colophon. It is an ordinary block at the end of
  the page, at the bottom of the rail, so it only comes into view when you
  scroll to the bottom (like opencode.ai). Its links show `[ ]`, which fills to
  `[-]` on hover or focus.
- **Contents column (essays only, ≥1280px):** `article.js` adds `body.has-toc`
  and a third column, `.toc`, listing the essay's h2s.

Breakpoints:

| Width | What changes |
|---|---|
| < 1280px | Contents rail hidden |
| < 1200px | Homepage sections stack the label above the content |
| < 1024px | Rail becomes a sticky top bar; footer stacks at the end of the page |
| ≤ 700px | Nav bracket numbers and the name text hide so four links fit |
| ≤ 640px tall (desktop) | Nav stops being sticky, so it can't overlap the footer |

## Behaviour (JavaScript)

Everything is progressive enhancement. With JS off, every page still reads and
navigates fully.

- **`site.js` (every page):**
  - **Copy button** on `.code-window` blocks. It starts hidden, and JS shows it.
    On the homepage, `data-copy-source="jsonld"` copies all the page's JSON-LD.
  - **Theme button** (above).
  - **Markdown view.** The footer's bot icon links to the page's `index.md`.
    With JS on, it fetches that file and shows it in place of the page, with
    dimmed Markdown markers, live links and "Copy Markdown". The view stays on
    across pages in that tab (`sessionStorage`) until the smiley turns it off.
- **`writing/article.js` (essays):**
  - **Lightbox:** click, Enter or Space on a figure opens it; Esc closes it and
    returns focus.
  - **Play-once video:** `<video data-play-once>`.
  - **Contents:** only built when an essay has 3 or more h2s.
  - **Older / Newer:** read by fetching `/writing/` and finding this essay's
    neighbours. Publishing a new essay therefore needs no edits to older essays.

## Markdown versions and `llms.txt`

`tools/md.py` converts each page's `<main>` to `index.md` next to its
`index.html`, and writes `/llms.txt`, an index of the site's Markdown versions
for AI agents. Each `.md` opens with a note to cite the HTML page instead.
Each page links its Markdown with `<link rel="alternate" type="text/markdown">`.

- **The HTML is the source of truth.** Re-run `python3 tools/md.py` after **any**
  page edit, and commit the regenerated files.
- `python3 tools/md.py --check` (also run by `tools/check.py`) fails if any
  generated file is stale.
- The converter understands this site's components: hero, career list, essay
  list, code windows, FAQ `<details>`, figures and video, blockquotes, and the
  author bio. If you add a new kind of component, check its `.md` output, and
  extend `Converter.block()` in `tools/md.py` if needed.

## Invariants (don't break these)

1. **The JSON-LD is deliberate content.** Change it only on purpose.
2. **The FAQ text must match the FAQPage JSON-LD.** The visible homepage FAQ
   (`<details class="faq-item">`) mirrors the schema word for word, in the
   same order. Edit both together.
3. **Essays are listed in four places, newest first:**
   - the visible list in `writing/index.html`
   - the `Blog` JSON-LD `blogPost` array in `writing/index.html`
   - the homepage's three latest (`index.html`, `#writing`)
   - `sitemap.xml`

   They must agree.
4. **Generated files are current:** `**/index.md` and `llms.txt`.
5. **No cruft.** Every CSS selector should match something. Don't keep styles
   or JS for components no page uses; add them when a page first needs them.

`python3 tools/check.py` verifies 2–4, plus that all JSON-LD parses, that
relative links resolve, and that the JS parses.

## Publishing a new essay

Work in two passes, as the existing essays did.

**Pass 1: publish on the site**

1. **Create the folder.** Make `writing/<slug>/` (lowercase, hyphenated). Copy
   the most recent essay's `index.html` as the template.
2. **Update the head.**
   - `<title>`, `meta description`, `canonical`
   - Open Graph and Twitter tags: title, description, image,
     `article:published_time`, tags
   - The `BlogPosting` JSON-LD: headline, description, `datePublished`, image,
     `@id` = `…/writing/<slug>/#article`. No `sameAs` yet.
   - The `BreadcrumbList` JSON-LD
3. **Write the body.**
   - Breadcrumb, `.article-eyebrow` ("Essay"), `.article-title` (h1),
     `.article-dek`, `.article-meta` (date and read time)
   - `.article-lead` with `header.jpg` (1600px wide) and its caption
   - The body in `.article-body`: `<p>`, `<h2>` (they become the Contents),
     `<figure>`, `<blockquote>`, `.code-window`
   - The colophon line and the author bio. No `.distribution` block yet.
   - Images need meaningful `alt` text; figures can use `.webp`
4. **List it.**
   - Add a row at the **top** of `writing/index.html`'s visible list, and an
     entry at the **top** of its `Blog` JSON-LD `blogPost` array.
   - Add a row at the **top** of the homepage's `#writing` list, and remove the
     oldest so it shows three.
   - Add a `<url>` to `sitemap.xml`.
5. **Regenerate and check:**
   ```sh
   python3 tools/md.py
   python3 tools/check.py
   ```
6. **Preview.** Check the essay in both themes, on a phone width and on a wide
   screen.
7. **Commit and push to `main`.**

**Pass 2: after cross-posting to LinkedIn and Medium**

1. **In the essay:** add a `sameAs` array with both URLs to the `BlogPosting`
   JSON-LD, and a `.distribution` block ("Also published on …") after the
   colophon.
2. **In both lists:** add `.essay-alts` links (LinkedIn ↗ · Medium ↗) to the
   essay's row on the homepage and in `writing/index.html`.
3. **Finish:** run `tools/md.py`, then `tools/check.py`, then commit and push.

## Other common changes

- **Copy edits to the homepage or an essay:** edit the HTML, then run
  `tools/md.py` and `tools/check.py`. If you edit the FAQ, edit the FAQPage
  JSON-LD identically.
- **Footer social links:** these are in the `.site-footer` block, which is
  repeated in every page (there's no build step to share it). Change all 10
  pages the same way. The homepage also carries a commented-out Substack link,
  ready to enable.
- **Styling:** shared things go in `site.css`, essay-only things in
  `writing/article.css`, and homepage-only layout in `index.html`'s `<style>`.
  Use the tokens. Check both themes and the widths in the breakpoint table.
