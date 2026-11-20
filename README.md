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
python3 -m http.server 8000 --bind 127.0.0.1   # preview at http://127.0.0.1:8000
python3 tools/md.py              # regenerate Markdown + llms.txt after any page edit
python3 tools/check.py           # run all checks before committing
```

Pages use relative links and assume trailing-slash URLs (`/writing/<slug>/`),
which is how Vercel serves folders. Preview from the repo root so `/` resolves.
Some Python versions serve `.md` as a download locally. That's harmless, since
the in-page Markdown view still works and Vercel serves `text/markdown` via
`vercel.json`.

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
| `vercel.json` | Only sets headers: `Content-Type` for `.md` and `llms.txt`, and `X-Robots-Tag: noindex` on `.md` so search engines list the HTML pages, not their Markdown copies. AI agents can still fetch them. |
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
| ≤ 40em tall (desktop) | Nav stops being sticky, so it can't overlap the footer (in em, so it scales with the visitor's font size) |

## Behaviour (JavaScript)

Everything is progressive enhancement. With JS off, every page still reads and
navigates fully.

- **`site.js` (every page):**
  - **Copy button** on `.code-window` blocks. It starts hidden, and JS shows it.
    On the homepage, `data-copy-source="jsonld"` copies all the page's JSON-LD.
  - **Theme button** (above).
  - **Markdown view.** The footer's bot icon links to the page's `index.md`.
    With JS on, it fetches that file and shows it in place of the page, with
    dimmed Markdown markers, live links, "View page" and "Copy Markdown". The
    smiley icon or "View page" switches back. It's deliberately not
    remembered: a reload or another page shows the normal page. The theme
    choice, by contrast, is remembered.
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

1. **The JSON-LD is deliberate content.** Change it only on purpose. It must
   never include an `email` property, and no page may publish an email address
   or `mailto:` link. That's a deliberate privacy choice.
2. **The FAQ text must match the FAQPage JSON-LD.** The visible homepage FAQ
   (`<details class="faq-item">`) mirrors the schema word for word, in the
   same order. Edit both together.
3. **Essays are listed in four places, and they must agree:**
   - the visible list in `writing/index.html` (newest first)
   - the `Blog` JSON-LD `blogPost` array in `writing/index.html` (newest
     first, same order)
   - the homepage's three latest (`index.html`, `#writing`)
   - `sitemap.xml` (appended, oldest first)
4. **Each essay's URLs point at its own folder.** That covers canonical,
   `og:url`, images, the JSON-LD and the breadcrumb.
5. **Generated files are current:** `**/index.md` and `llms.txt`.
6. **No cruft.** Every CSS selector should match something. Don't keep styles
   or JS for components no page uses; add them when a page first needs them.

`python3 tools/check.py` verifies 1's no-email rule and 2–5. It also checks
that all JSON-LD parses, every page links its Markdown version, relative links
resolve, and the JS parses.

## Publishing a new essay

Work in two passes, as the existing essays did. The safest method is to copy
the most recent essay and then **replace every occurrence of its slug**. Then
delete whatever is specific to that essay. `tools/check.py` fails if any of
the old essay's URLs survive in the new essay's `<head>`, or if a field points
anywhere other than the new folder.

**Pass 1: publish on the site**

1. **Create the folder.** Make `writing/<slug>/` (lowercase, hyphenated).
   Copy the most recent essay's `index.html` into it.
2. **Add the header image.** Name it `header.jpg`, about 1600px wide. On
   macOS: `sips -Z 1600 header.jpg`. Note its pixel height.
3. **Update the head.** Search for the old slug and fix every hit. The fields
   are:
   - `<title>`, `meta description`, `link rel="canonical"`
   - Open Graph: `og:url`, `og:title`, `og:description`, `og:image`,
     `article:published_time`, the `article:tag`s
   - Twitter: `twitter:title`, `twitter:description`, `twitter:image`
   - `BlogPosting` JSON-LD:
     - `@id` (`…/writing/<slug>/#article`), `headline`, `alternativeHeadline`
       (the dek), `description`, `image`
     - `datePublished` and `dateModified` (both the publish date), `url`,
       `mainEntityOfPage`, `keywords`
     - Remove the template's `sameAs` (Pass 2 adds it back) and any
       `video`/`VideoObject` unless the new essay has a video.
   - `BreadcrumbList` JSON-LD: item 3's `name` and `item`
4. **Write the body.**
   - The breadcrumb's last item.
   - `.article-eyebrow` ("Essay"), `.article-title` (h1), `.article-dek`.
   - `.article-meta`: date, and read time (the existing essays work out to
     roughly 250 words per minute of body text).
   - `.article-lead`: `header.jpg` with its real `width`/`height` attributes,
     meaningful `alt` text, and a caption.
   - `.article-body`: `<p>`, `<h2>` (3 or more give the essay a Contents
     rail), `<figure>` with `<img>` (alt text required; `.webp` is fine),
     `<blockquote>`, `.code-window`. Delete the template's own figures, video
     and code.
   - End `.article-body` with the colophon line (`<p class="article-colophon">`).
   - Keep the author bio. Leave the Pass 2 comment in place of a
     `.distribution` block.
5. **List it.**
   - Add a row at the **top** of `writing/index.html`'s visible list (copy an
     existing `.essay-item`), and an entry at the **top** of its `Blog`
     JSON-LD `blogPost` array.
   - Add a row at the **top** of the homepage's `#writing` list, and remove the
     oldest row so it shows three.
   - Append a `<url>` for the essay to `sitemap.xml`. Set the `<lastmod>` of
     `/` and `/writing/` to the publish date.
6. **Regenerate and check:**
   ```sh
   python3 tools/md.py
   python3 tools/check.py
   ```
7. **Preview.** Check the essay, `/writing/` and the homepage, in both themes,
   on a phone width and on a wide screen. Check the Contents rail, the
   Older/Newer links and the Markdown view.
8. **Commit and push to `main`.**

**Pass 2: after cross-posting to LinkedIn and Medium**

1. **In the essay's `BlogPosting` JSON-LD,** add a `sameAs` array after
   `mainEntityOfPage`:
   ```json
   "sameAs": [
     "https://www.linkedin.com/pulse/…",
     "https://medium.com/@jeremiahdillon/…"
   ],
   ```
2. **In the essay body,** replace the Pass 2 comment with the block below. It
   goes after `.article-body` closes, just before `<aside class="author-bio">`:
   ```html
   <!-- DISTRIBUTION / CANONICAL NOTE -->
   <div class="distribution">
     <span>Also published on</span>
     <a href="https://www.linkedin.com/pulse/…" target="_blank" rel="noopener">LinkedIn ↗</a>
     <span class="dot">·</span>
     <a href="https://medium.com/@jeremiahdillon/…" target="_blank" rel="noopener">Medium ↗</a>
   </div>
   ```
3. **In both lists** (the homepage and `writing/index.html`), add this inside
   the essay row's `.essay-meta-right`, after `.essay-date`:
   ```html
   <span class="essay-alts">
     <a class="essay-alt" href="https://www.linkedin.com/pulse/…" target="_blank" rel="noopener">LinkedIn ↗</a>
     <span class="sep">·</span>
     <a class="essay-alt" href="https://medium.com/@jeremiahdillon/…" target="_blank" rel="noopener">Medium ↗</a>
   </span>
   ```
4. **Finish:** run `tools/md.py`, then `tools/check.py`, then commit and push.

## Other common changes

- **Copy edits to the homepage or an essay:** edit the HTML, then run
  `tools/md.py` and `tools/check.py`. If you edit the FAQ, edit the FAQPage
  JSON-LD identically.
- **Footer social links:** these are in the `.site-footer` block, which is
  repeated in every page (there's no build step to share it). Change every page
  the same way. The homepage also carries a commented-out Substack link,
  ready to enable.
- **Styling:** shared things go in `site.css`, essay-only things in
  `writing/article.css`, and homepage-only layout in `index.html`'s `<style>`.
  Use the tokens. Check both themes and the widths in the breakpoint table.
