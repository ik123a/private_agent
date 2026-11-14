# Private Agent — monetisation plan

Status: working product, no pricing, no packaging, no distribution.
Assets are already built. What is missing is a storefront and a first-run
experience, not more code.

---

## 1. What you are actually selling

Not "an AI agent". There are a thousand of those and they cost $20/month.

You are selling five things a subscription cannot copy:

| Asset | Why it sells |
|---|---|
| Runs on the buyer's GPU | No per-token cost, no rate limit, no outage |
| Nothing leaves the machine | Legal, medical, finance, defence-adjacent buyers will pay for this alone |
| Model is swappable | Buyer picks censored or not — the product does not decide for them |
| 140+ skills bundled | Research, bio, code, writing — out of the box |
| One-time price | Every competitor is a metered subscription |

**One-sentence pitch:**
> A private AI workspace that runs on your own machine — no subscription, no
> upload, no rate limits, your models, your rules.

Do not put the word "uncensored" in the storefront. Not because the product
isn't — it is — but because "uncensored" gets you dropped by every payment
processor (Stripe, Paddle, Lemon Squeezy all classify it as adult/AI content).
The product is a local workspace with configurable models. That is literally
true and it is what you sell. The uncensored capability is what makes people
stay after they buy, and it lives in the model pack and the docs, not the
checkout page.

---

## 2. The ladder

Four paid rungs, one free rung. Prices are one-time for desktop, annual for
agency.

| Tier | Price | What unlocks |
|---|---|---|
| **Free** | $0 | 1 agent, 1 scheduled job, chat only, core skills pack |
| **Solo** | $49 | 4 agents, 5 jobs, media pipeline, all skill packs, updates |
| **Studio** | $99 | 16 agents, 25 jobs, MCP servers, artifact preview, priority support |
| **Agency** | $299/yr | 64 agents, unlimited jobs, commercial use, 5 seats |
| **Model Pack** | $19 | Pre-tuned abliterated Modelfiles + one-click puller (see §4) |
| **Setup call** | $150 | 45-minute remote install + model selection |

The free tier must be genuinely useful and genuinely limited: chat works, one
agent works, the scheduler does not. That is the line that converts.

Why $49 and not $9: a $9 buyer expects a finished installer and refunds on day
two. A $49 buyer expects a tool and reads the docs. The support cost per dollar
is lower at $49, and the audience you want (people with a GPU) has already
spent $1200 on the hardware.

---

## 3. Where the money actually comes from

Ranked by realistic revenue in the first 90 days:

1. **Model Pack ($19)** — zero marginal cost, 2 hours to build, converts at 2-3x
   the base product because it removes the single hardest step (picking and
   configuring a local model). Sell it as an upsell on the download page.
2. **Solo ($49)** — the volume rung. Expect 60-70% of paid units here.
3. **Setup calls ($150)** — sells to the non-technical 15%. Two a week pays rent.
4. **Agency ($299/yr)** — one or two in the first quarter, but they renew and
   they refer.
5. **Studio ($99)** — the smallest rung by volume and the highest support load.
   Keep it, price it high enough to discourage the 80% who will not need it.

Realistic 90-day model at a mediocre launch:

```
traffic             20,000 visitors   (one Show HN front page + r/LocalLLaMA)
free downloads       2,000            (10% of traffic)
paid conversion         90            (4.5% of downloads — above average for dev tools)
  Solo  $49 x 55    = $2,695
  Pack  $19 x 25    = $  475
  Studio $99 x 8    = $  792
  Agency $299 x 2   = $  598
                       ------
gross                 $4,560
processing fees (4%)  $  182
net                   $4,378
```

That is one mediocre launch. A launch that lands a Hacker News top-5 and a
retweet from someone with a LocalLLaMA following does 3-5x that.

Steady state after the launch spike, if you do nothing: roughly $400-900/month
from search traffic and word of mouth. Add one content piece a month and it
compounds.

---

## 4. The Model Pack — build this first

This is your differentiator and it takes an afternoon.

Contents:

```
models/
  qwen2.5-7b-uncensored.Modelfile     # abliterated, daily driver, 4.7GB
  qwen2.5-14b-uncensored.Modelfile    # heavy reasoning, 9GB
  deepseek-r1-14b-uncensored.Modelfile# chain-of-thought, 9GB
  phi4-mini-uncensored.Modelfile      # router, 2.5GB
  heretic-8b.Modelfile                # writing / roleplay, 5GB
  pull.py                             # detects VRAM, pulls what fits, registers
  README.md
```

`pull.py` is the product. It:

1. Reads VRAM and RAM.
2. Pulls only models that fit (your registry already scores this).
3. Registers each in Private Agent's model registry with the right context and
   tool-use flags.
4. Writes a default Modelfile with a clean system prompt and sane temperature.
5. Reports what it skipped and why.

The Modelfiles matter because a raw abliterated model still inherits broken
defaults. Your `PARAMETER temperature` and `SYSTEM` lines are what makes the
difference between "jailbroken but stupid" and "just works".

Price it $19 separately, or bundle it into Studio.

---

## 5. Licences

`backend/core/licensing.py` is wired and tested. Usage:

```bash
# mint — never ship this file's secret to a buyer
python -m backend.core.licensing machine
python -m backend.core.licensing mint SOLO LIFETIME
python -m backend.core.licensing mint AGENCY 20271231 --bind

# verify on the buyer's machine
python -m backend.core.licensing verify PA-SOLO-LIFETIME-TRND6AY0HHWWXAF272PB
```

Before you ship:

1. Replace `LICENCE_SECRET` with 32 random bytes. `python -c "import os;print(os.urandom(32))"`
2. Keep the minting CLI out of the public repo (or the secret is public).
3. Gate on `load()` at startup and write the tier caps into the settings screen.

Do not build a licence server. A cracked copy is a marketing expense; the
people who crack it were never going to pay, and the ones who buy will be the
ones who value the updates.

---

## 6. Payment and storefront

| Processor | Verdict |
|---|---|
| **Polar.sh** | Best fit. Built for developer tools, tolerant of AI, handles tax |
| **Lemon Squeezy** | Good checkout, will drop you if the copy says "uncensored" |
| **Gumroad** | Most tolerant, worst fees (~10%), good for the Model Pack |
| **Stripe direct** | Cheapest fees, but you are the merchant of record — tax headache |
| **Paddle** | Strict content review, avoid for v1 |

Start on **Polar** for the main product and **Gumroad** for the Model Pack. Both
take ~10 minutes to set up and neither needs a company registration in most
jurisdictions.

Do not sell from your own checkout until you are past ~$3k/month. Tax handling
is not worth the 3% you save.

---

## 7. Distribution — the actual sequence

**Week 1 — packaging.** This is the blocker. You cannot sell a `.py` file.
1. `build.py` already produces a PyInstaller bundle. Verify `PrivateAgent.exe`
   launches on a clean Windows VM with no Python installed.
2. Sign the exe (Azure Trusted Signing, ~$10/month) or SmartScreen will eat 40%
   of your downloads.
3. Wrap it in Inno Setup: install to `%LOCALAPPDATA%`, create a Start Menu entry,
   run on launch.
4. First-run wizard: detect Ollama → if absent, offer the download link → detect
   VRAM → recommend a model → pull it. **This is the single highest-leverage
   thing you can build.** Every abandoned install is a lost sale.

**Week 2 — storefront.** Landing page, 60-second demo video (screen recording,
no talking head), pricing table, download button, 3 screenshots of the actual
UI. Your `docs/screenshots/` folder already has the frames.

**Week 3 — launch.**
1. **Show HN** — Tuesday or Wednesday, 8-10am ET. Title: `Show HN: A private AI
   agent that runs entirely on your GPU`. Not "uncensored" — "private" and "local"
   get upvotes, "uncensored" gets flagged.
2. **r/LocalLLaMA** — same content, different framing: "I built a full agent
   workspace around Ollama models — feedback welcome." Answer every comment.
3. **X/Bluesky** — a 5-tweet thread of screenshots.

**Week 4+ — compounding.**
- One blog post a week: "How I run a 14B model on 6GB of VRAM", "Building a
  private research agent", "Local vs cloud: the real cost of a token".
- A Discord. The community is the retention mechanism, not the product.

**What not to do:** do not run paid ads. At $49 with no brand, your CAC will be
$80+ and you will lose money on every sale.

---

## 8. The three things that will kill this

1. **First-run friction.** If a buyer has to install Python, Ollama, and edit a
   YAML file, you lose 70% of them. The wizard is not optional.
2. **SmartScreen.** An unsigned exe that hooks a shell and reads files looks
   exactly like malware to Windows. Sign it.
3. **Scope creep.** You have 140 skills and a research agent and media
   generation and a scheduler. None of that sells. "Private, local, one-time
   price, works on my GPU" sells. Ship that sentence, then everything else.

---

## 9. The order to build it

1. Model Pack + `pull.py` (a day, $0 cost, highest margin)
2. First-run wizard (two days, highest conversion impact)
3. Signing + Inno Setup installer (a day, prevents 40% loss)
4. Licence gate in the settings screen (two hours, the module is done)
5. Landing page (a day)
6. Launch

Everything after that is content and support. The code is already ahead of the
business; stop writing features and start shipping artefacts.
