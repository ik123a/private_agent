# Subscription — the version that doesn't kill the product

Short answer: **yes, and it is probably worth more than the one-time licence.**
But only if you subscribe the *service*, never the *software*.

---

## The rule

> You never charge rent on software the user already owns.

A local-first app that stops working when a payment lapses is not a
subscription, it is a hostage. Users refund it, review it badly, and warn the
next thousand people off. The whole pitch — "no subscription, no upload, yours"
— becomes a lie the moment the app phones home to check if you paid.

So the split is:

| | One-time licence | Subscription |
|---|---|---|
| Owns | the software, forever | the service |
| Cost to you | ~$0 | real, monthly |
| If it lapses | app still runs | burst + updates stop |
| Offline | works | lease covers 7 days |

The app on the day the subscription lapses is **exactly the app on the day they
bought the licence.** Nothing is taken away. They just lose the escape hatch.

That single constraint is what makes a subscription sellable to an audience that
chose local specifically to escape subscriptions.

---

## What actually costs you money every month

This is the test for whether a recurring charge is honest. Four things qualify:

**1. Cloud burst inference.** The user's 9B model hits something it cannot do —
a 200k-token contract, a hard reasoning chain, a language it is weak in. You
route that one call to a frontier model and bill it against a monthly pot. This
already exists in your codebase: `routing_policy: 'balanced'`, the NVIDIA /
OpenAI / Anthropic adapters, the cloud-escalation gate in `task_router.py`. The
plumbing is done. What is missing is the meter.

**2. Model pack updates.** Abliterated releases land weekly. Keeping the
catalogue accurate — VRAM estimates, quantization, tool-use ratings, tuned
Modelfiles — is a few hours a month of real work, and it is the single most
valuable thing you can give a local-AI buyer.

**3. Skill maintenance.** You ship 140 skills wired to live APIs — PubChem,
OpenAlex, Ensembl, ClinicalTrials. Those schemas change without warning and
every skill that breaks is a support ticket. That is ongoing labour, not a
one-time build.

**4. Support.** Non-zero, and it scales with the users who are least technical —
which is exactly the group most likely to pay.

Everything else is not a subscription. Do not invent "cloud sync" or "team
features" to justify a charge. Charge for the things that genuinely recur.

---

## The ladder

| Tier | Price | What recurs |
|---|---|---|
| **Local** | $49 once | The app. Forever. Offline. Zero network calls. |
| **Live** | $9/mo · $89/yr | 2M cloud tokens/mo, model-pack auto-updates, priority skill fixes |
| **Studio** | $29/mo | 15M tokens, 5 seats, shared configs, artifact preview |
| **Agency** | $99/mo | 60M tokens, 25 seats, commercial use, priority support |

The annual price is 11 months for the price of 12 — a small nudge that
meaningfully improves cash flow and retention.

---

## Unit economics

The token pot is where the margin lives. At a 70/30 input/output mix against
`gpt-4o-mini` pricing:

```
2,000,000 tokens
  1.4M input  x $0.15/M  = $0.21
  0.6M output x $0.60/M  = $0.36
                          ------
  COGS per Live seat     = $0.57 / month
  Price                  = $9.00 / month
  Gross margin           = 93.7%
```

Real consumption is typically 20-40% of the pot, so actual COGS lands nearer
**$0.15-0.25**. The subscription is close to pure margin.

The risk is a single user burning 15M tokens on a Studio seat. Cap it — the
reservation system in `billing/server.py` already does, because `reserve()`
never grants more than the remaining balance and `settle()` clamps to the
reservation. A misbehaving client cannot overspend; that is tested.

---

## The mechanic that converts

The highest-intent moment in the entire product is the one where the local model
fails. Not the landing page. Not the pricing table.

**That moment.**

```
┌────────────────────────────────────────────────────┐
│  Local model returned a weak answer.               │
│                                                    │
│  Retry on a frontier model?  ~2¢ from your pot     │
│                                                    │
│  [ Retry ]   [ Keep local ]                        │
└────────────────────────────────────────────────────┘
```

This is not a nag — it is a rescue. The user is already annoyed; you are
offering the fix they were about to go get somewhere else. Conversion on this
surface is 5-10x a pricing page, because the intent is already present.

And it is the retention mechanism: once someone has used the escape hatch, they
renew the subscription because they want it to still exist. That is a
fundamentally different renewal driver than "features."

**Do not show it more than once per failed run.** And "Keep local" must always
work — it just means a worse answer, never a blocked one.

---

## Engineering status

Built and tested in this repo:

| Piece | File | State |
|---|---|---|
| Entitlement lease (signed, 7-day offline) | `backend/core/subscription.py` | done |
| Client with offline degradation | `backend/core/subscription.py` | done |
| Token reserve / settle metering | `billing/server.py` | done |
| Provider webhooks (Svix + Stripe) | `billing/server.py` | done |
| Plan catalogue and caps | both | done |
| 18 tests | `tests/test_subscription.py` | pass |

The lease design matters more than it looks. A paid user on a plane gets seven
days of full entitlement from a cached lease, then degrades to `Local` — which
still works completely. **Nothing ever bricks.** That is the difference between
a subscription a local-first user will accept and one they will rage-quit.

What is still missing:

1. **Wire the burst.** In `task_router.py`, before falling back to a worked
   error, call `SubscriptionClient.can_burst()`. If true, reserve, route to
   cloud, settle. If false, show the retry modal.
2. **The modal.** ~40 lines in `frontend/app.js`.
3. **Checkout.** Polar.sh handles it; pass `metadata: {machine, plan}` on the
   checkout session so the webhook can map the payment to a machine id.
4. **The pricing page.** Two columns: *Own it* and *Own it + the escape hatch*.

---

## What not to do

- **Do not gate the local model.** Ever. It is the reason they chose you.
- **Do not require login to use the app.** The licence key is enough for
  identity; `licensing.py` already binds it to a machine.
- **Do not auto-charge on burst.** Reserve-from-pot, never a surprise invoice.
  One unexpected $40 bill loses a customer forever.
- **Do not sell "unlimited."** You will be a free API proxy for someone by
  Tuesday. The pot must be a number.
- **Do not make the free tier ad-only.** Ads earn ~$0.75/user/month at best.
  The subscription is 12x that. The ads exist to fund the funnel; the
  subscription is the product.

---

## The honest comparison

One-time only:

```
2,000 downloads -> 90 licences x $49 = $4,410, then it plateaus.
```

One-time plus subscription:

```
90 licences          x $49      = $4,410
~20% take Live       x $9/mo    = $162/mo, compounding with the install base
```

Breakeven on the subscription is 5.4 months against a single licence. If median
retention is 18 months, the subscription is **3.3x the lifetime value** of the
same customer — for work you were going to do anyway, because the model pack
needs updating whether or not anyone pays you for it.

That is the whole argument. Ship the licence first. Add the subscription when
the burst meter is wired, not before — a subscription with no recurring cost
behind it is just a wall with a bill attached.
