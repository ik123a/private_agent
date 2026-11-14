# Launch — the seven days between here and first revenue

The product is built. Nothing in this document is code.

---

## The one sentence

If you remember nothing else:

> **A buyer who cannot get a working model in ninety seconds is not a customer.**

Everything below serves that. `firstrun.py` exists because a 70% first-run
abandonment rate is the difference between $4,000 and $1,200 on the same
traffic.

---

## Day 0 — verify the wizard on a clean machine

Not your machine. Yours has Python, Ollama, and 140 skills already configured.
Spin up a Windows VM with nothing installed and run:

```powershell
python firstrun.py --check     # does it detect hardware correctly?
python firstrun.py             # does a non-technical human get through it?
```

Three things to confirm:
- It finds the GPU (or correctly reports CPU-only).
- It does not try to fill C: when D: has 360GB free.
- The recommendation is a model that clears 12 tok/s.

If any of those fail, fix them before anything else. This is the funnel.

---

## Day 1 — sign the binary

An unsigned exe that runs a shell, reads files, and talks to a local port is
indistinguishable from malware to SmartScreen. Without signing you lose roughly
40% of downloads at the "Windows protected your PC" dialog.

**Azure Trusted Signing** — ~$10/month, the cheapest path for an individual
since it dropped the three-year business requirement. Sign both the installer
and the exe.

Then build the installer:

- **Inno Setup**, free, one `.iss` file.
- Install to `%LOCALAPPDATA%\PrivateAgent` — no admin prompt.
- Create a Start Menu shortcut.
- Bundle `firstrun.py` as a post-install step, or call it from the app's first
  boot.

---

## Day 2 — the landing page

One page. No nav bar, no blog, no "about us".

```
H1:  A private AI agent that runs on your GPU
H2:  No subscription. No upload. Your models, your rules.

[ Download for Windows ]        Free · 84 MB
[ Buy Solo — $49 ]              No ads, unlimited agents

--- three screenshots of the actual UI ---

runs on Ollama · 140+ skills · works offline · BYO API keys
```

Rules:
- Screenshots must be real. You have `docs/screenshots/` with fifteen of them.
- No stock imagery.
- The free download button is the primary action, and it does not require an
  email address. An email gate on a free download costs you more in lost users
  than the list is worth.
- Put the privacy paragraph next to the download button, not in a footer:

> The free tier makes two network calls a day to fetch your credit balance. It
> sends a random machine id and nothing else — no prompts, no files, no history.
> The paid tier makes no network calls at all except the model provider you
> configured.

---

## Day 3 — host and checkout

- **Domain** — a real one. Ad networks and payment processors both reject IPs
  and free subdomains.
- **Hosting** — Cloudflare Pages for the landing page (free), a $5 VPS for the
  ad service, Caddy in front for TLS.
- **Checkout** — Polar.sh. Ten minutes, handles tax, tolerant of AI tooling.
- **The Model Pack** — Gumroad, $19, delivered as a zip with `pull.py` inside.

Do not write your own checkout. Do not use Stripe directly until you are past
$3k/month.

---

## Day 4 — the launch post

**This is the highest-variance day in the entire plan.** One front page is worth
six months of organic traffic.

### Hacker News — post Tuesday or Wednesday, 8–10am ET

```
Show HN: A private AI agent that runs entirely on your GPU

I built this because I wanted a local assistant that could actually do things
— run commands, read my files, search the web — without sending any of it to
a server.

It's a FastAPI backend plus a single-page frontend. The model runs through
Ollama, so it works offline and costs nothing per token. There are 140+ skill
runbooks bundled (research, code review, writing, some science databases).

The first-run wizard detects your VRAM and pulls the largest model that still
runs above ~12 tok/s. On an RTX 2060 that's a 9B model at about 12 tok/s. On a
4090 it's a 14B at full speed.

Everything is local: no account, no telemetry, no cloud. The free tier shows a
sponsor page in your browser to earn runtime credits; the paid tier removes it
and makes no network calls at all.

Not asking for money here — I'd like to know what breaks on your hardware.

https://yourdomain.com
```

Rules for HN:
- Post as yourself, reply to every comment within the first two hours.
- Never argue. "Good point, that's a real limitation" beats a defence.
- Do not say "uncensored". It gets flagged and the thread dies.
- The last line ("I'd like to know what breaks") is the most important one. It
  invites engagement instead of applause.

### r/LocalLLaMA — same hour, different framing

```
Title: Built a full agent workspace around Ollama — what should I fix?

I've been running local models for a while and got tired of stitching together
a chat UI, a tool loop, and a memory store every time. So this is one app:
chat, an execution harness, a scheduler, vector memory, and 140+ skill runbooks.

Model picks are by VRAM — the wizard scores the catalogue against your actual
card and won't recommend something that runs at 3 tok/s.

[3 screenshots]
[link]

Happy to answer anything about the harness or the routing.
```

---

## Days 5–7 — convert the traffic

Traffic without a gate is a wasted launch. Standing up the funnel the same week:

1. **Free download** — no email gate, no account.
2. **Three sessions unlimited, then the credit gate.** Never mid-generation.
3. **The interstitial**: `[ Watch 30s sponsor ]  [ Buy Solo — no ads, $49 ]  [ Not now ]`
4. **The "Not now" path always works for the rest of the day.** Hard walls create
   refunds and one-star reviews.

Expected on 2,000 downloads from a decent launch: **90 paid units** at a 4.5%
blended rate, roughly **$4,500 gross**.

---

## What to do if the launch flops

It probably will the first time. That is normal and it is not a signal about the
product.

- **Under 50 upvotes in an hour** — the title is wrong, not the product. Repost
  in two weeks with a concrete claim instead of a description.
- **Upvotes but no downloads** — the landing page fails. The H1 or the
  screenshots.
- **Downloads but no paid conversions** — the gate is too soft or too hard.
  Move the free window from three sessions to one day.
- **Refund requests** — first-run is still broken on some hardware. Read every
  one; they are free QA reports.

---

## The honest summary

You have more product than business. The code is ahead of the revenue by six
months. The next dollar is not in another feature — it is in a signed installer,
a first-run wizard that works on a stranger's machine, and one good launch post.

Ship the artifact. Everything else follows.
