# site — the download page

One file, no build step, no framework, no npm. Drop the folder on Cloudflare
Pages and it is live.

```
site/
  index.html      the page
  _headers        cache + security headers (Cloudflare Pages reads this)
  robots.txt
  assets/
    workspace.png the one screenshot on the page
```

---

## Before it goes live

**1. The download link.** Both download buttons point at
`/download/PrivateAgent-Setup.exe`. Either upload the signed installer to
`site/download/` (and remove the `Disallow: /download/` line from `robots.txt`
if you want the file indexed — you probably don't), or point the href at your
release host:

```html
<a class="btn" href="https://github.com/YOU/private-agent/releases/latest/download/PrivateAgent-Setup.exe">
```

**2. Swap the screenshot.** `assets/workspace.png` is a real frame, but the
session in it is a test fixture — it shows a fixture model name and a
generated chart. Take one screenshot of a real session with a real model and
drop it in its place. Same dimensions (1440×900) means no layout change.

There are other image slots commented in the file if you want more later. The
current page uses exactly one image on purpose: eight empty-state screenshots
read as vapourware, one good frame reads as a product.

**3. Check the numbers.** The page claims 84 MB, 140+ skills, 90 seconds to
first answer, and a 12 tok/s floor. Every one of those is a number a
skeptical visitor will test. Update them if they drift.

**4. Do not add the word "uncensored"** anywhere on this page, in the title,
or in any launch post. Payment processors drop the account and Hacker News
flags the thread. The product can do what it does; the page does not have to
announce it.

---

## What's on the page

| Section | Purpose |
|---|---|
| Hero | one sentence, download button, privacy paragraph next to the button |
| 01 Workspace | execution trace panel — what the agent loop actually does |
| 02 Memory | on-disk panel — where the data lives, which is the whole pitch |
| 03 Models | VRAM table — the real reason local installs fail |
| 04 Served locally | startup log — LAN access, no account |
| 05 Privacy | a six-row inventory, not a paragraph of promises |
| 06 Pricing | free / $49 once / $9 optional |
| 07 FAQ | seven answers that pre-empt the refund requests |

---

## Design notes

- Type: Inter Tight (UI), Instrument Serif (one pull-quote and the hero's second
  line), JetBrains Mono (labels, numbers, panels).
- One accent: `#ffb020`. Everything else is a two-tone dark scale.
- Motion: elements fade up once on scroll via IntersectionObserver, disabled
  under `prefers-reduced-motion`. No parallax, no scroll-jacking, no cursor
  effects.
- The grain overlay is one inline SVG turbulence layer at 3.5% — it stops the
  near-black background from banding on cheap panels.
- No horizontal overflow at 360 / 390 / 640 / 768 / 1024 / 1280 / 1440 / 1920.

---

## Serve it locally

```powershell
cd site
python -m http.server 5500
# http://127.0.0.1:5500
```

Or just open `index.html` — no build step means `file://` works too.
