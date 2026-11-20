# Working on jeremiahdillon.com

Read `README.md` first. It explains how the site is built and how to publish.

## Rules

- **No build step, ever.** Keep it plain HTML, CSS and vanilla JS. Don't add
  frameworks, package managers, bundlers or dependencies.
- **Pushing `main` deploys to production.** Commit and push only when the owner
  says so. Show them the diff and the check results first.
- **The HTML is the source of truth.** After any page edit, run
  `python3 tools/md.py` to regenerate `**/index.md` and `llms.txt`. Never
  hand-edit those generated files.
- **Before any commit, run `python3 tools/check.py`** and make sure it passes.
- **Treat JSON-LD as content.** Change it only when the task calls for it.
  Keep the visible FAQ identical to the FAQPage schema.
- **Never publish an email address.** Not in the JSON-LD (no `email`
  property), not as a `mailto:` link, not in any page. One was deliberately
  removed; `tools/check.py` fails if one appears.
- **Keep the design system.** Use the colour tokens in `site.css` (no hard-coded
  colours). Keep it greyscale, with Inter and JetBrains Mono, and AA contrast in
  both themes. Keep it fully usable without JS.
- **No cruft.** Don't leave unused selectors, dead code or leftover classes.
- **Nav and footer markup is repeated in every page.** Change all of them the
  same way.

## Verifying a visual change

1. Serve the repo root with `python3 -m http.server 8000 --bind 127.0.0.1`.
2. Check light and dark themes. The footer's theme button forces either, or
   emulate `prefers-color-scheme`.
3. Check these widths: 390, 768, 1024, 1280, 1440 and 1920px. There must be no
   horizontal scrolling.
4. Check that the footer appears only at the end of the page, and that
   keyboard focus is visible.
