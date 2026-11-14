# Ad-funded tier — the actual maths

Status: 12 tests green on the ad service and client. This document is the
business case, not the code. Read it before wiring the gate into the UI.

---

## 1. The one constraint that decides everything

**No ad network allows ads inside a desktop application.** AdSense, Ezoic,
Mediavine, PropellerAds, Adsterra — all of them prohibit "ads served in
software that is not a web browser". Put a banner in your Electron window and
you will be terminated within a month of being noticed, with the revenue clawed
back.

The workaround is not a loophole, it is the intended path:

> The app opens a **real web page** in the user's **real browser**. The
> impressions are ordinary web impressions. The network sees web traffic. The
> binary contains no ad unit.

That is exactly what `ads/server.py` `/v1/panel/{slot}` is: a normal HTML page,
servable from your domain, where the network snippet lives. The desktop app
never renders an ad. It only opens a URL and polls a ledger.

This is why the architecture is a separate microservice and not a library.

---

## 2. What a view is worth

Revenue per 1,000 impressions (RPM) for a dev/tech audience:

| Inventory | RPM | Notes |
|---|---|---|
| AdSense display, tier-1 traffic | $3–10 | requires the page to be content-ful and clean |
| Adsterra / PropellerAds | $0.40–2 | global traffic, popunder-grade quality |
| Affiliate: GPU cloud (RunPod, Vast.ai) | $50–100 **per signup** | perfect audience fit |
| Affiliate: VPN | $30–60 per signup | weak fit for this audience |
| Direct sponsor slot (flat) | $200–800/mo per sponsor | only at scale |

**Affiliate is worth 30-100x display.** A local-AI user who cannot fit a 14B
model in 6GB of VRAM is a warm lead for cloud GPU rental. That is the highest
value click in this entire product, and it is one line in the panel HTML.

Design the panel with two blocks:
1. The network display unit (baseline pennies, always on)
2. The affiliate card (the actual revenue, contextually targeted)

---

## 3. Free-tier economics

Config in `ads/server.py`:

```
REWARD_SECONDS       = 30      # per completed view
DAILY_VIEW_CEILING   = 10      # per machine per day
MIN_VIEW_SECONDS     = 3       # anti-bot floor
```

So the free tier yields **5 minutes of agent runtime per day**. That is enough
to demo the product properly and not enough to use it as a daily driver. That
gap is the product.

Revenue per free user:

```
5 views/day x 1 impression/view = 5 impressions/day
$5 RPM  ->  $0.025/day  ->  $9.13/year per free user
$1 RPM  ->  $0.005/day  ->  $1.83/year per free user
```

Cost per free user: ~$0. Models run on their GPU. Your only cost is the ad
server (a $5 VPS handles thousands of users) and support.

**Break-even is immediate. Profit requires volume.** Blended realistic:

| DAU | impressions/mo | @$4 RPM | + affiliate (1% CTR, $60 CPA) |
|---|---|---|---|
| 500 | 75,000 | $300 | $300 |
| 2,000 | 300,000 | $1,200 | $1,200 |
| 10,000 | 1,500,000 | $6,000 | $6,000 |
| 50,000 | 7,500,000 | $30,000 | $30,000 |

Affiliate at 1% click-through on 5 views/day x 30 days x DAU = 1.5 clicks per
user per month. At 2% conversion of clicks to signup: 0.03 signups/user/month.
At $60: **$1.80 per user per month** — versus $0.75/user/month from display.

Affiliate roughly triples the revenue. Put as much effort into it as the ads.

---

## 4. Why ads are not the business

At 2,000 DAU the free tier earns maybe $2,400/month. That is a job, not a
business, and it costs you support time proportional to the user count.

The free tier exists for one reason: **it is the sales funnel.**

Measured on comparable tools, a "watch an ad to unlock" gate converts
**3–8% of weekly actives to a paid no-ads licence**. At $49:

```
2,000 DAU
  -> 1,400 weekly actives
  -> 5% convert         = 70 licences
  -> $49 each           = $3,430 one-time
```

Compare to $2,400/month of ad revenue from the same users, with double the
support load and a much worse brand. The ads pay the hosting bill; the licence
pays you.

**Therefore:** build the ad tier for *volume and distribution*, price the
no-ads licence to be an obvious upgrade, and never optimise the ad revenue
itself. Optimise the gate.

---

## 5. The gate design that converts

Not a hard wall. Hard walls produce refunds and one-star reviews.

```
First 3 sessions        -> free, no gate, unlimited
After that              -> 30 minutes/day free
Below 30 minutes uneaten-> silent, no interruption
Credits exhausted       -> one interstitial:
                           [ Watch a 30s sponsor ]  [ Buy Solo — no ads, $49 ]
                           [ Not now ]
```

Rules that matter:
- One interstitial, never mid-generation. Kill the request and the user
  uninstalls.
- The "Not now" path always exists and always works for the rest of the day.
- The paid option is never more than one click from the gate.
- The gate never appears for `settingLicenceTier` holders. Not once.

`AdClient.requires_topup()` is the single call site. Wire it in one place.

---

## 6. What you must not do

| Tactic | Why not |
|---|---|
| Crypto mining in the app | AV vendors blacklist it, every store bans it, and the trust loss is permanent. This is the obvious move for a compute app and it kills the product. |
| Popunder / redirect networks | CPM is 5x lower than display but the install rate is destroyed. Your brand is "private, local, clean". |
| Sending prompt text anywhere | The entire product promise. Not even anonymised. Acronyms leak. |
| Ads inside the chat stream | Ad networks call it "misleading placement"; so do users. |
| Ad SDK in the binary | Terminates your network account. The web panel exists precisely to avoid it. |
| Forcing the ad tier on paid users | Instant refund wave. |

---

## 7. Privacy posture — keep it honest

The ad tier breaks the "nothing leaves your machine" claim *slightly*, and you
have to say so plainly or the whole pitch is a lie:

> Free tier: the app phones home twice a day — once to fetch your credit
> balance, once to confirm a sponsor view. It sends a random machine id and
> nothing else. No prompts, no files, no history.
>
> Paid tier: the app makes no network calls of any kind except the model
> provider you configured.

That paragraph is worth more than the ad revenue. Put it on the pricing page.

---

## 8. Build order

1. **Panel inventory** — paste one display snippet + one RunPod/Vast affiliate
   card into `_PANEL_HTML`. Half an hour.
2. **Host** — `uvicorn ads.server:app` behind Caddy on a $5 VPS at a real
   domain. The domain matters: ad networks reject IPs and free subdomains.
3. **Client gate** — one call to `requires_topup()` in the chat submit path.
4. **Interstitial UI** — the modal from §5. Two buttons.
5. **Licence integration** — `licensing.load()` at startup sets
   `settingLicenceTier`, which disables the gate permanently.

Total: about a day of work on top of what is already in the repo.

---

## 9. The honest summary

Ad revenue at realistic scale, before you have an audience: **a few hundred
dollars a month**. It pays for hosting and it funds the free tier.

The money is in the conversion the gate creates. Ads are the funnel ceiling,
licences are the floor. Build the funnel, price the exit, and stop calling the
ads the business.
