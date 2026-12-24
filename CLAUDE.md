# CLAUDE.md — 360 CE Ops

Guidance for Claude Code sessions working in this repository.

## Companion repo

This dashboard is a consumer of — and the control plane for — `mkmk749278/360-v2` (the engine). Before working here, read in order:

1. **`ARCHITECTURE.md` in 360-v2** — the whole system on one map (all four repos, the
   three planes, state map, deployment). §1 says what this repo owns and must never do;
   §4.6 is this repo's own subsystem entry. Read it first — the rest lands faster after.
2. `OWNER_BRIEF.md` in 360-v2 — operating contract, role boundaries, business rules
3. `ACTIVE_CONTEXT.md` in 360-v2 — current engine state, open queue
4. `docs/360CE_OPS_PLAN.md` in 360-v2 — design document for this app

`ARCHITECTURE.md` is **not mirrored here** — one canonical copy, by the same rule this
repo already lives by: the fix for a drifting mirror is not a second mirror.

## Your role here

Same as in 360-v2: CTE with full technical ownership. Read briefs every session. Update `ACTIVE_CONTEXT.md` (in 360-v2) at session end if anything here changed materially.

**Times in the session chat are in IST (owner, 2026-11-20).** Every time told to the owner in chat (next check-in, CI or deploy ETA, reminder, when something finished) is Indian Standard Time, written like "11:00 AM IST", never UTC alone: the owner reads it on a phone in India. Convert first (IST = UTC + 5:30; 05:00 UTC is 10:30 AM IST); add the UTC time in brackets only when it helps match a log or an ops page. Chat only: the ops pages, the engine and logs stay UTC end to end.

For every change, ask: **"how does this make signals more profitable for paid subscribers?"** If the answer is engineering polish without a measurable effect on subscriber-visible quality, defer.

## Scope of this repo

Diagnostic dashboard **and the engine control plane** (promoted 2026-06-20). Diagnostic-first, but no longer read-only: the owner's manual control of the engine (auto-mode flips, kill switch, and — over time — manual close / per-user settings) lives here. Monitoring of signals/positions/PnL stays primarily in the Lumin app; **ops owns control**.

> **Correction 2026-07-25: Telegram is NOT banned in India — it works.** This doc
> previously gave "Telegram is banned in-region" as the *reason* ops owns control.
> That premise was false. The decision stands on its own — ops is the auditable,
> owner-gated, PRG-confirmed control surface and that is where control belongs —
> but it is a standing owner decision, not a consequence of Telegram being
> unreachable. Do not re-derive product or routing choices from the old premise.

Three deliverables live in this repo:

- **The web dashboard + control plane** (`app/`) — FastAPI + HTMX, deployed at `ops.luminapp.org`.
- **The 24/7 monitoring agent** (`app/agent/`) — a separate container (`python -m app.agent.runner`, 60s poll cycle) running the Tier-0 safety detectors (naked position, signing-service down, engine/Redis stale, …). Alert state is a Redis-backed dedup/escalation FSM (`alert:state:{fingerprint}`, in-memory fallback); it pages via FCM push (Telegram notifier retained in code) and pings a healthchecks.io heartbeat after each clean cycle. The web app's `/alerts` page reads the same Redis state.
- **The native ops mobile app** (`mobile/`) — owner-only Flutter Android app over the ops `/api/v1` JSON surface (see `mobile/README.md` and `docs/OPS_MOBILE_APP_PLAN.md`). Its CI (`.github/workflows/mobile-apk.yml`) generates the Android scaffolding with `flutter create`, so `mobile/android/` is not committed.

**This repo is also where "dark" becomes visible.** Money-path work in the engine
ships dark — invisible to users, *live to the owner* (see `CLAUDE.md § Project
Phase` in 360-v2). The measurement runs from day one; ops is where the owner
actually reads it. So a dark engine change is not finished until its ops surface
exists: a panel, a table, or a truth-report section readable the same day.
"Measured but nowhere to look" is an unfinished change, and building that surface
is this repo's job.

Control doctrine (non-negotiable for every write surface):
- **Owner-gated end to end.** Writes call the engine's owner-gated endpoints; the dashboard's static Bearer token is owner-tier on the engine. Everything stays behind the auth gate (password + TOTP when enrolled).
- **Audited.** Every control action is appended to the audit log (`app/audit.py` → `OPS_AUDIT_LOG`). Audit writes are best-effort and never block the action — being able to hit the kill switch matters more than logging it.
- **PRG + confirm.** Control routes use POST→redirect→GET so a refresh can't re-fire an action; destructive actions (engage kill switch, switch to LIVE) require an explicit confirm.
- **The engine is the source of truth.** Ops never holds control state locally; it reads it back from the engine after every write.

## PnL % leads; R is the bridge, never the headline

Owner, 2026-08-02: *"that R is purely confusing — 3% SL still only 1R and 0.3 SL
0.3R. only show PnL, calculate only that."*

**He is right, and the engine settles it.** `signal_dispatch` sizes every
position at a **fixed notional** — `raw_qty = notional / entry_price` — so the
stop distance appears **nowhere** in the sizing formula. R divides each outcome
by its own stop, which equalises trades only when size is scaled inversely to
that stop. It is not. So a trade losing 0.80% and one losing 6.14% both read
exactly `−1.00R` while costing $4.00 and $30.70 of the same $500.

That is not presentation, it changes conclusions:

- **It misranks paths.** On the 2026-08-02 window `MEAN_REVERT` reads
  worst-in-book by R (−0.481R) while losing **$2.02** per trade;
  `MA_CROSS_TREND_SHIFT` reads mid-table (−0.293R) while losing **$11.05** —
  five times more money from the path R called healthier, because its median stop
  is 5.15% against MEAN_REVERT's 1.09%.
- **It flipped a sign.** The same day's SAR arms read **+0.035R** and
  **−0.041%** — R said the mechanism made money, the money said it lost — because
  the winners sat on tighter stops (3.25%) than the losers (3.46%), so dividing
  by the stop inflated the wins and shrank the losses.

So every measurement page leads with **PnL %**, computes its aggregates and win
rates from it, and ranks by it. R stays visible, muted, one column, because the
Strategy Lab and the edge matrix are keyed in R and a reader moving between them
needs the bridge — but it is never what a verdict is read from here.

Corollary: **a percentage needs no denominator, so it cannot shrink its own
population.** R silently drops rows with no entry-risk stamp; PnL keeps them.
Where the two counts differ, say so on screen.

**The open question this raises is the owner's, not ours:** either keep showing
money (done), or size positions by risk so that R becomes meaningful and the book
is equalised. The second is a money-path change and needs sign-off — do not
re-derive it as a display fix.

## Re-check the claim before you test it (mirrors 360-v2's)

The engine's `CLAUDE.md` carries the full rule; it applies here with extra force,
because **this repo's output is sentences as much as numbers.** A page states what
its figures mean, and a wrong sentence over correct figures is still a wrong page
— "copy is part of the measurement", one level up.

On 2026-08-01 `/signals/entry-features` shipped a paragraph telling the owner that
`TREND_PULLBACK_EMA`'s TP1 sat inside its stop and implying the fix was to raise
it. Both numbers in that paragraph were right and the implication was wrong;
testing it took one query against data already exported. Before writing a
sentence that recommends an action, falsify the action, not just the number.

## Change-management protocol (mirrors 360-v2's)

Every change ships via PR. Fresh topic branch off `main`. Design-summary in the PR body before code review. Never push to `main` directly — a `main` push auto-deploys (measured 5m30s – 7m58s, see below) and bypasses review.

**Wait ~10 minutes before checking CI here, and ~8 more for the deploy.**

Measured 2026-09-03, because the numbers that stood here were wrong by enough
to mislead a session that trusted them:

| | This file used to say | Measured |
|---|---|---|
| `lint + tests` | ~4 min | **6m52s – 10m15s** (n=4) |
| Deploy to the VPS | ~60s | **5m30s – 7m58s** (n=7) |

Both had drifted far enough to change what a reader does. The CI figure sent me
to poll a job less than half way through; the deploy figure had me reading a
page for a change that was still building, concluding the panels had not
shipped. Cross-repo, also measured the same day: the engine's `test` job runs
**4m54s – 7m31s** and its deploy **1m18s – 2m17s**; `lumin-app`'s APK build is
**7 – 11.5 min**, though its unit-test step fails at ~1m35s when it fails.

Polling a check run that cannot have finished yet burns API calls and turns one
wait into six — sleep the known duration first, *then* read the conclusion.
These are expected durations, not deadlines: a job still running at the mark
gets another wait.

**Re-derive rather than trust this table.** It is a constant asserting a
property of a moving system, which is the defect this repo has recorded under
several names, and it will go stale again:

```bash
gh run list --workflow=ci.yml     --json startedAt,updatedAt,conclusion --limit 10
gh run list --workflow=deploy.yml --json startedAt,updatedAt,conclusion --limit 10
```

**Correction 2026-09-26: most of that cost was the network, not rendering.**
The paragraph that stood here blamed page renders (3.8s/test on the
render-heavy files). Instrumented, one suite run made **1,638 real HTTP
requests** — 1,108 to the *production* engine (`ENGINE_API_BASE` defaulted to
`https://api.luminapp.org` and nothing overrode it, including 9
`POST /internal/diag/catalog/run`), 491 to GitHub, 39 to Binance — each render
waiting on a real round trip that CI answered with a 401. `tests/conftest.py`
now points every base URL at a `.invalid` host and refuses non-local httpx and
socket traffic (`tests/test_network_guard.py` pins it). The same suite then ran
in **1m47s** locally, and the 115s guest-control test in 7s. Re-derive the CI
figure above after a few hermetic runs; a new test that "needs" the network
needs a stub instead.

## The cross-repo contract tests did NOT run in CI (2026-09-17; wired 2026-09-26)

Many tests here drive the **engine's real** assembler rather than a fixture,
because "a fixture chooses a location and then agrees with you about it" cost
this repo a session twice (`zone_distance_atr`, the price-action lane card).
Measured, not counted from memory — **20 skip sites across 11 files**
(`grep -rc "no engine repo beside ops" tests/*.py`), plus `test_sar_hold.py`
via a module-level `skipif` and `test_system_health.py`, which degrades rather
than skipping: it derives the container roster from both compose files and
`continue`s past the engine's, so in CI it silently checks half of what it
reads as checking.

Each locates the engine as a sibling of the ops checkout and **skips when it is
absent**. Neither `ci.yml` nor `deploy.yml` checks that repo out — one
`actions/checkout@v4` each, no `repository:` anywhere — so **every one of them
skips on every CI run, and always has.** Their only runtime is a local
side-by-side checkout of both repos.

So when engine #1037 deleted `SignalRouter`'s `send_telegram` / `format_signal`
parameters, ops #222 and engine #1037 were both green over a contract that was
about to break, and the break surfaced on a developer's machine rather than in
either repo's CI. The docstrings written that day asserted the opposite — *"ops
CI checks the engine out at its own ref"* — which is this file's own recurring
defect: **a claim about a moving system, checkable in one command**
(`grep -c actions/checkout .github/workflows/ci.yml`), that nobody ran. It
matters which way round it is, because the true version is the sharper one:
nothing guards this contract in either direction, so the local run is the whole
guard and a green CI says nothing about it.

**Three of those sites were worse than skipping in CI — they could never run
anywhere.** `test_dark_promotion_refusals.py` (x2) and
`test_price_action_page.py` hardcoded `pathlib.Path("/home/user/360-v2")`, and
`test_sar_hold.py` used it as the `$ENGINE_REPO` default: one container's
absolute layout, so those contracts skipped silently on every other machine as
well — including the engine's own `decide` conjunction, which is the mirror
`rule_unmet` exists to be pinned against. All four now read `$ENGINE_REPO`
first and fall back to the resolved sibling, so the pointer is a fact about the
checkout rather than about one box.

**The skip reason now names the CI fact** (*"no engine repo beside ops — and CI
never checks it out either"*), because the previous wording — *"engine repo not
checked out beside ops"* — reads as a local convenience and is precisely what
let a reader believe CI covered it. A skip line is the instrument here; make it
say what it means.

**The pattern that does survive CI is beside them.**
`test_atr_trail_contract.py`, `test_track_record_contract.py`,
`test_sar_engine_contract.py` and `test_router_drops_position_lock.py` assert
the same kind of cross-repo agreement and never import the engine — they pin a
**byte-identical shared vector** and drive ops' own reducer against it, with
the engine-side test pinning the same vector. Where a contract can be expressed
as data rather than as an import, that is the version CI can actually run, and
it is the first thing to reach for on a new one.

**Closing the rest of the gap is not free and is an owner call**, which is why
it is recorded here rather than shipped: the engine is private, so a clone needs
the `GH_PAT` secret; `actions/checkout` refuses a `path:` outside the workspace,
so it has to be a `git clone` step; the engine's own deps (numpy, aiohttp) must
be installed or the import **errors** instead of skipping — which is exactly the
`ModuleNotFoundError` that masked the real `TypeError` on 2026-09-16; and ops CI
would then go red for engine-main changes on an unrelated ops PR. If it is ever
wired, **a failed clone must fail the job**, because the skip is silent by
construction and a green tick over a skipped contract is the state we are
already in. The smaller companion is a shared `tests/engine_repo.py` helper so
there is one writer of that path and one skip reason instead of three idioms.

**Wired 2026-09-26, on the owner's go-ahead** (test-suite audit, "fix
everything"). Both halves shipped together:

- `tests/engine_repo.py` is now the one writer of `ENGINE_REPO` (`$ENGINE_REPO`,
  else the sibling) and of the skip reason. Before it, only four of the fifteen
  contract files honoured `$ENGINE_REPO`, so a CI job cloning the engine
  anywhere but the sibling path would have run four and silently skipped the
  rest. `test_engine_repo_pointer.py` now fails on a local copy of either.
- `.github/workflows/contracts.yml` clones engine `main` with `GH_PAT`, installs
  the engine's deps **under ops' pins** (ops' fastapi 0.110 / httpx 0.27 win —
  the contract is ops' reader in ops' environment), runs exactly the files that
  import `tests.engine_repo`, and **fails on any SKIPPED line**. A missing
  secret or failed clone is red with its remedy named, never a skip. It runs on
  PRs and daily, and is a separate workflow from `lint + tests` so an engine-main
  change reads as a contract failure rather than as the ops suite breaking.
  Measured locally with the engine present: 15 files, 399 passed, 0 skipped;
  without it, 28 SKIPPED lines, and the job fails.

**If `contracts` is red on a PR that touched nothing engine-facing, read the
engine's recent merges before this PR** — that is the contract doing its job.

## What the Strategy Lab is (and what it must not do)

`/strategy-lab` is the owner-facing surface of the engine's **Autonomous Portfolio**
(Layers A–G — see `OWNER_BRIEF.md § 3.11` in 360-v2). It renders the
Strategy×Context edge matrix, the per-gate KEEP/TUNE/DROP audit, the allocator's
would-do panel, and the counterfactual measurement arms.

Two rules, both learned the hard way:

- **Measurement arms are not strategies.** `@FIXED`/`@ATR`/`@TUNED`/`@DSV2`/`@GOV`/
  `@SARBASE`/`@SAREXIT` are stamped from the *same candidates* as the real rows, so
  counting them in the per-strategy rollup double-counts the candidate. The list
  lives in `strategy_lab.MEASUREMENT_SUFFIXES` and mirrors the engine's
  `geometry_ab._VARIANT_SUFFIXES` — **keep them in sync.** They drifted once
  (@TUNED/@DSV2/@GOV shipped engine-side and ops never learned about them) and
  quietly inflated the rollup for a week.
- **Ops ports the engine's math, it does not invent it.** Reducers here are ports of
  engine functions; the thresholds are mirrored and displayed in the UI footer for
  honesty. If a number here disagrees with the truth report, ops is wrong. Mirror
  the engine's **denominators** too: a rate divided by "all bucketed rows" where the
  engine divides by "resolved rows" agrees only until the two populations differ.
- **A panel must be measured on the population the page is showing.** A summary
  computed over the whole ledger while the table beside it is filtered is not a
  summary of anything the owner is looking at. `/signals/sar` shipped a split panel
  reading all 267 rows above a table showing 149 (#90, fixed #91) — pooling
  delivered, router-dropped and gate-killed candidates into the one number an
  adoption decision reads. Every count is measured with **every filter applied
  except its own**; a selector applied to its own counts makes each option describe
  only itself.
- **Truncate after filtering, never before.** `reduce_sar_signals` defaulted to
  `limit=300` and cut inside the reducer, ahead of `filter_sar_signals` — so every
  filter ran on the newest 300 pairs of a ~2,000-pair ledger, roughly 4 hours of it.
  That starves the rarest and most important population hardest: **"Delivered to
  users" silently meant "delivered, within the newest 300"** — 4 emitted rows against
  152 enqueued and 144 suppressed, and only the delivered ones can justify changing
  what users receive (#97, 2026-07-28). A row cap is a *render* bound: apply it in the
  route, after every filter, and say on screen when it bit.
- **Disclose concentration; don't silently average it.** Overlapping entries into
  one move resolve at the same exit price and are not independent evidence — three
  BUSDT rows stamped 00:04 / 00:47 / 01:34 all exited at 0.1959 and carried 3/8 of a
  bucket. Show the distinct-outcome count beside the trade count. De-duplicating is
  a judgement call; counting them silently is not.
- **Copy is part of the measurement.** A panel asserting "a near-deterministic loss"
  directly above a bucket reading 38% win rate is wrong on screen even when every
  number is right, and explanatory text that names a *cause* for missing rows must
  be true of those rows. Say whether an R is gross or net — #90 predicted a
  cost-inclusive figure and then measured a cost-free one.

## Replayed vs live — what `/signals/sar-live` shows that no other page can

Added 2026-07-30 (#106) alongside engine #832. Every measurement surface in this repo
before it was a **replay**: a candidate is stamped, and a resolver scores it later.
That answers *"would this have been profitable"* and says nothing about whether the
mechanism is **operable** — whether the level can be computed in time, parked, and
acted on before the outcome is known.

It also inherits the resolver's health, which is not a theoretical risk: on
2026-07-30 `/signals/sar` had 8 of 19 rows unresolved and **all four of the window's
winners were among them**, so the −0.682R on screen was a fact about a starved refresh
budget. A loss-selected sample is worse than no sample, because it looks like an answer.

`/signals/sar-live` reads arms the engine stepped forward inside its monitor loop, so
an open row carries the stop the mechanism *would have parked right now*. Three rules
specific to it:

- **The file's age leads the page, before any number on it.** A frozen arm file renders
  as a book of open trades beside accurate live prices — exactly how the replay ledger
  looked healthy on 2026-07-29 with an 11.6h-old newest resolution. **A working price
  feed is not evidence the measurement is running.**
- **…and the file's age is not the arm's age (#108).** The first cut graded liveness on
  the file's mtime alone, then fetched the live Binance price itself and printed it
  beside whatever stop the row happened to hold, under the words *"the stop the
  mechanism would have parked right now"*. On 2026-07-30 the file was **18 seconds old
  and correct** while two KORUUSDT arms in it had consumed **zero** bars in 2h19m — one
  with a parked stop the price had already crossed by 5.45%. The page reported "LIVE — 3
  arms running, stepped inside the monitor loop." **A surface cannot grade its own
  liveness on a clock it supplies**: the rule above, broken from the other side, by us.
  Freshness is per-arm — the engine stamps `last_advance_at`, `bars_behind` and
  `stalled`, this page leads every open row with them, and a negative distance-to-stop
  is badged `crossed` rather than printed as one more percentage, because it is a
  contradiction (the level was breached and the arm did not act), not a near miss.
- **Missing, empty and stale are three different states, and the engine's 60s heartbeat
  is what separates them.** File missing = the monitor loop is not running the arms;
  current and empty = running, nothing open (the quiet case, *not* a fault); stale =
  the loop stopped stepping. The first cut of the engine ledger wrote only on change,
  so an idle engine produced no file and this page reported a fault that was not
  happening — this repo's own *"blank needs a cause before it gets a caption"* rule,
  broken one repo over and caught by the owner minutes after deploy.
- **An arm can be born a replay, and the page that says "this is not a replay" owns
  checking it (#109, engine #836).** An arm anchors to the newest closed bar the store
  holds at creation, and nothing checked that the bar was *current*. For a promoted
  mover — REST re-seed only, no WS klines — ACHUSDT's 15m series was ~40h stale, so the
  arm read SAR-at-entry off a 40h-old bar and its first advance walked 39.5 hours of
  history in one pass. **Every freshness column #108 added read healthy on it**, because
  by the time it was written the arm genuinely was fresh — freshness answers "is this
  stop current", never "was this row earned". The engine now stamps `anchor_bars_behind`
  / `first_step_bars`; this page grades on them, runs a bars-vs-lifetime check on rows
  written before them, and **excludes a replayed arm from every R** — counted, named,
  never averaged in. Two corollaries: a **missing stamp is not a pass** (the rows
  without one are exactly the rows with the bug, so they get `unverified`, its own
  bucket), and the panel **renders whether or not anything failed** — a check that
  appears only when it trips teaches the reader that its absence means "fine" when it
  equally means the check stopped running.
- **Where two denominators are defensible, publish both (#109).** R divides by the SL
  distance at entry — but when SAR governs, that stop is *cancelled*, and SAR's own was
  wider than it on 14 of 27 handovers in the owner's window (mean 1.25×, max 2.81×). The
  same loss reads −1.90R against the designed risk and −0.71R against the risk actually
  parked. `r_level_risk` sits beside `r_level` and neither is called "the" R; the win
  rate is stated **once**, because a positive denominator cannot change a sign and
  printing it twice would imply two populations. Exactly the both-fills rule below, one
  denominator over.
- **Both fills are shown and neither is called the result.** `@level` is the parked stop
  touched intrabar; `@confirm` is the flip confirmed at the close and exited at market.
  Their difference is the cost of confirmation. There is deliberately no blended `avg_r`
  and a test asserts the key does not exist — collapsing them before that cost is known
  is choosing the answer, and the one you would choose is the flattering one.
  Timeframes (5m/15m) are reported separately for the same reason: pooled, the headline
  moves with the timeframe mix instead of the mechanism.

## The dark feed (`/signals/dark-live`) — a page that says nothing until a row closes

Added 2026-07-31 (#111, engine #839) for the owner's question: *"15 paths and only
`MOVER_TREND_PULLBACK` is our volume — what happened to the others?"* Each row is a
real signal the scanner was willing to send with one gate loosened, diverted before
the queue, so nothing here reached a channel, a push, the app feed or an order. That
sentence and *"a user would have seen this"* are different, and the page must never
merge them — the router's second layer is not applied, so the count over-reports a
feed size.

Two rules the page learned the day after it shipped:

- **A measurement page that shows nothing until a row resolves cannot answer the
  question it was built for.** The first cut rendered open rows as entry price and
  two dashes; a dark row resolves up to six hours later and never at all if its
  candles stop, so the owner's first read was a list of symbols (owner-caught
  2026-07-31, hours after deploy). Open rows now carry a live mark, the unrealized
  move, unrealized R against the *engine's* stamped SL distance, and room to each
  level — with the whole book marked in **one** request (`/fapi/v1/ticker/price`),
  never one per row, because a page whose cost scales with open trades is the hot-path
  shape the cost rules forbid. Unrealized numbers stay out of every realized column
  and out of the per-path table entirely.
- **MFE without MAE bounds nothing.** Every lane recorded how far a trade ran in
  our favour and none recorded how far it went against us first, so no question
  about stop distance could be answered — the optimistic reading of "tighten the
  stop" and the pessimistic one differed by more than the whole edge under
  discussion, because the gap is exactly *did the winners survive it*. Both
  halves now render side by side on `/signals/dark-live` and `/signals/sar-live`,
  and both are in the exports; a one-sided excursion column looks complete and
  silently answers nothing.
- **`INSUFFICIENT` has two causes and they must never be pooled** (2026-08-01).
  `no_walk` is a series that never arrived; `partial_window` is a row that *was*
  walked, where the walk did not cover its window. The second used to be called
  an EXPIRED and scored 0R — a claim about bars nobody looked at. ROBOUSDT
  expired on 309 bars of a 362-minute window and ARBUSDT on 329 of 365, so 89
  minutes of unexamined bars were reported as the setup doing nothing, and a
  touch inside them would have been booked as a zero. Different faults, different
  fixes: "blank needs a cause before it gets a caption", applied to a status.
- **A truncated measurement is not a smaller version of the whole one** (2026-08-03,
  engine #869). The owner asked this page for *"max PnL before hitting SL"* and *"same
  exit strategies like Held to stop"*, and neither was answerable — not for want of a
  column, but because the engine's dark walk **stops at the first TP1-or-SL touch**. So
  `mfe_pct` on a row that closed at TP1 is bounded by the TP1 distance *by
  construction*: it says how far the trade ran before its own exit and is structurally
  silent on how far it was going to run. Rendering it under the words "max profit" would
  have been a number that is always about right and never means what it says. Everything
  after that touch was never walked, which is the same reason no held-to-stop or
  laddered exit could be priced. The engine now walks a **second arm** with TP1 removed
  (`dark_emission._walk_hold`) and ops prices the Profit tab's catalog off its stamps
  (`app/data_sources/dark_exit_sim.py`). The two peaks render in separate columns and
  the page says why — pooling a truncated series with a complete one and averaging is
  how a page reports the market when it is describing its own walk.
- **A second arm needs its own sweep, or it freezes when the first one finishes.** The
  held arm exits at the stop, which is normally *later* than the row's own TP1 — so a
  resolve loop keyed on `status == OPEN` stops advancing exactly the arm built to
  outlive that exit. Engine-side the population is now "owed a verdict on **either**
  arm", the freshness stamps grade whichever arm is still walking, and a row is done
  only when both are. This is #835's shape (a measurement riding another object's
  lifetime), avoided rather than paid for again — the tell was that "the row is closed"
  and "there is nothing left to measure" had quietly become the same sentence.
- **The strategy catalog is one catalog.** `dark_exit_sim.build_catalog` mirrors
  `exit_sim.build_catalog`'s keys, labels and order, and a test asserts it — a reader
  moving between `/profit` and `/signals/dark-live` must not have to check which "TP1
  full" is which. Where the two genuinely differ, the *page* says so rather than the
  numbers diverging silently: the BE arm is the Profit tab's approximation, ported
  deliberately, with its optimistic direction named on screen.
- **Charge the fee to the baseline too.** Every exit method is compared against the
  row's own SL/TP1 outcome; charging the round trip to the methods and not to the
  baseline manufactures an edge out of the fee. A test asserts that two identical exits
  show zero edge.
- **Refuse a leg you cannot price, and refuse the whole row with it.** A ladder leg at a
  TP level the engine never stamped cannot fall through to the stop — that books a loss
  the method may never have taken, and the shortfall then reads as the method performing
  badly rather than as missing data. `level_not_stamped` is its own skip reason, on
  screen, counted apart from "the arm is still running" and "written before the arm
  shipped", because the reader's next move differs for each.
- **A concentration key is not portable between lanes, and porting one blind would
  have printed the exact reassurance it exists to prevent** (2026-08-07). The
  price-action page groups a run by **time** — 90 minutes, three times the engine's
  per-symbol emit throttle — because that lane re-enters a trending symbol every 30
  minutes and one 4.5h burst carried its whole sign. Copying that key here finds
  almost nothing: a dark candidate is diverted at the `signal_queue.put` site
  **before** `SignalRouter._process`, so no per-symbol cooldown applies to it at all,
  and its repeats are spread across hours instead of bunched. Median gap between
  consecutive stamps on one symbol·side is **~12 hours**; only ~15% fall inside the
  window. So the run key reads **1.10 rows/group, worst run 3 rows and 8% of the
  loss** — *concentration is not a problem here* — over a book where the worst **ten
  campaigns** (symbol·side across the whole window; 59 rows, **13%**) take the
  selection from **−119.85% to +4.40%**. **82% of rows sit in a multi-row campaign
  against 17% in a multi-row run.** Both render, neither is "the" number, and nothing
  de-duplicates. Two things to keep: a window that derives from a throttle on one
  lane is a **chosen** grouping on a lane with no throttle, and the page says which it
  is; and re-detection here understates the loss (one row per campaign reads −0.342%
  against −0.199% per row) — the opposite direction from #816, so "de-duplicate to be
  safe" is not a safe default either.
- **A coverage count says how many rows are missing and cannot say which way they
  lean — grade the subset on the column every row has** (2026-08-07). The exit-method
  table said *"measured over 217 rows … 245 excluded"*, which reads as a sampling
  caveat and is a **directional** one: the priced rows averaged **−0.3215%** against
  **−0.1706%** for the retired ones, and all the still-running rows were winners. The
  held arm's reach also varies by path — **54%** of `MOVER_AVWAP_SCALP` against
  **24%** of `FAILED_AUCTION_RECLAIM` — so a pooled average is weighted quite
  differently from the per-path table below it. The row's own SL/TP1 `pnl_pct` is
  recorded on **every** row whichever bucket it lands in, so the always-present column
  is what grades the subset the second arm defines. Corollary that decides how to read
  the table: a lean shared by both sides cancels out of **"vs the row's own exit"**
  (same rows, same baseline) and does not cancel out of the absolute avg/total — so
  the edge column survives and the level does not. Nothing is reweighted: a
  rotated-out mover is not missing at random, and de-biasing needs a model of why the
  candles stopped.
- **…and a mark is only honest beside a row that can say whether it is still true.**
  This is #108 one page over, and it was avoided rather than paid for a third time:
  freshness is graded on the **engine's** stamps (`last_resolved_at`, `bars_behind`,
  `resolve_misses`), never on ops' own clock, and it leads the live columns. A row
  written before those stamps is `unverified` — its own bucket, because a missing
  stamp is not a pass. A level already crossed while the row still says OPEN is
  badged, not printed as one more negative percentage: the resolver walks bars in
  order and would have closed it, so those bars never arrived. And the open panel
  publishes **both** denominators — every marked row, and only the rows still being
  advanced — which agree while the lane is healthy and diverge exactly when it is not.

## `/signals/entry-features` — now vs later, on the same rows

Added 2026-08-01 (engine `src/entry_features.py`) for the owner's question:
*"taking entry is matter, how we are taking entry based on only EMA or what,
what if we add some more data to that"* — and *"we need to know the difference
as of now vs later"*. Extended the same day to every dark-feed path, on the
owner's follow-up: *"concentrate on entry, on which bases entry is confirming
especially on Trend pullback EMA and mover AVWAP"*.

**A feature set is not portable just because the code that computes it is.** The
first cut of that extension copied MVRTP's feature list onto every path, and the
owner caught it: that list was chosen for MVRTP's blindness — a three-SMA
pullback trigger that never looks at volume — so it measures nothing on paths
that fail elsewhere. What each path needs comes from reading *its* mechanism:

| Path | Confirms on | What it has no notion of |
|---|---|---|
| `MOVER_TREND_PULLBACK` | price vs SMA7/25/99 + one ATR | volume, and everything in `smc_data` |
| `TREND_PULLBACK_EMA` | 1H EMA21/50, then six **booleans** on 5m | the magnitude of any of them |
| `MOVER_AVWAP_SCALP` | anchored VWAP + slope + volume | where in the move it is |

TPE records *that* each threshold was crossed and never by how much, so its
features are the magnitudes behind its own gates (1H trend separation, where in
the 40–60 RSI band it fired, how far `prev_high` broke, how much of the impulse
leg the pullback gave back). MVAVW already gates on volume and slope; the anchor
is computed and then used only to produce a VWAP, so its age, the leg's size and
the number of prior returns to it are unconsulted — and `leg_move_pct` is exactly
what `execution:overextended` is about, the gate carried past on 21 of the 65
dark rows.

**The registry is not mirrored here.** Which features a path declares, in what
order, and which way a rule filters all arrive in the ledger's `spec` block,
written by the engine that decides them. `FALLBACK_SPEC` exists only so a
pre-`spec` ledger still renders, and the page **says on screen** when it is used
— a silent fallback is a mirror nobody knows is a mirror. This is the direct
lesson of `MEASUREMENT_SUFFIXES`, which drifted for a week: the fix for a
drifting mirror is not a second mirror, it is one writer and one reader.

**`tp1_r_multiple` is the row to read first**, and it is not a candidate filter
like the others — it is chosen by the evaluator, exact at stamp time, and it
bounds what every other row can achieve. `TREND_PULLBACK_EMA` ran a median
designed R:R of **0.79** in the 2026-08-01 dark window (TP1 nearer than the
stop), needing 54% to break even and posting 35% over 17 decided rows; TP1 is the
nearest 5m swing extreme, capped by ATR percentile, with nothing flooring it,
while `_enforce_tp_ladder_monotonicity` floors tp2 at 2.0R and tp3 at 4.0R.

**That is a description, not a lever, and this page said otherwise for half a
day.** Simulated on the 11:00 window (55 decided rows), flooring TP1 at 1.0R moves
the book from −0.081R to between −0.186R and −0.404R; at 1.5R, to between −0.245R
and −0.536R. It reproduces on the 08:26 window, so the direction is not one
export's artefact. The winners barely clear their current targets — TPE's hit at a
median 0.59R against a 0.89R peak — and only 27% of decided trades ever moved 1R
in our favour, with a median excursion of 0.53R. The low target is what harvests a
move that small. Read the column as *what the book can possibly earn*; it points
at entry quality and loss size, and away from the targets. Any change to it is
TP/SL shape and therefore owner-sign-off either way.

**2026-08-02: this page is no longer only a what-if.** The owner asked for the
lane to be live, and engine `src/entry_quality.py` now runs a real gate in the
scanner's post-scoring chain. So the page carries **two** kinds of thing and must
never let them read as one:

- the **Live entry-quality rules** panel — rules that actually run and can cost a
  candidate its emission;
- the splits below it — what-ifs computed here and applied nowhere.

The old blanket *"Nothing on this page is applied"* copy is gone, and a route
test asserts it does not come back. Rules for the panel:

- **Measure it on the stamps, not on the join.** A candidate the gate suppressed
  never delivered, so it has no closed-signal record and cannot appear in
  `join_outcomes` — a panel built on the joined book would silently exclude
  exactly the population the gate acted on and render a live gate that had done
  nothing.
- **A suppression has no outcome here, and never will.** That column is a count.
  The forward measurement lives in the suppression audit (Strategy Lab → gate
  audit), because an enforcing gate starves its own evidence and stamping is the
  only thing that keeps its verdict arriving.
- **"Would have removed" colours inverted.** It is the performance of rows the
  rule would have *dropped*, so negative is the rule looking right — and it is
  published beside the delivered book's own average, because a removal figure
  with no denominator means nothing.
- **Unknown is its own bucket, and an enforcing rule that abstains is badged.**
  Fail-open is deliberate engine-side; the cost is that an inert rule reads
  exactly like a working one on every count except this column.
- **The mode is read off the rows the gate decided**, never mirrored from a copy
  of the engine's rule registry. `MEASUREMENT_SUFFIXES` drifted for a week; the
  fix for a drifting mirror is not a second mirror.
- **The panel filters with the table.** A gate summary over the whole ledger above
  a table showing one path is not a summary of anything the reader is looking at
  (#90, again).

Rules specific to this page:

- **Three buckets, never two.** `keep` / `drop` / **`unknown`**. Folding rows
  whose feature never computed into `keep` is how a candidate rule takes credit
  for rows it never filtered. The unknown count is on screen for every split.
- **The baseline does not move.** "Now" is the whole joined book on every row of
  the table, so the only thing changing down the page is which subset a rule
  keeps. A test asserts `now` is identical across two different thresholds — if
  it drifted, every Δ would be measured against a different thing.
- **Read n and kept-fraction before Δ.** A rule keeping 95% of the book has not
  been tested whatever its Δ says. The window that prompted the work had 46 MVRTP
  signals and 19 tested cells, one of which cleared 95% *in the backwards
  direction* against a ~62% familywise chance of a spurious hit.
- **Both denominators, as everywhere else.** R divides by the engine's
  `sl_distance_pct_at_entry` (#848); gross % sits beside it because the R-scored
  subset is not a random sample of the book.
- **An em-dash is not a zero.** A missing order book is not balanced depth; a
  missing level book is not a clear path. The engine returns `None` with a reason
  and this page renders the dash.
- **Never pool timeframes silently.** TPE triggers on 5m and the mover paths on
  15m; a volume ratio over 5m bars and one over 15m bars are different
  measurements. Every split reports the timeframes it covered and badges itself
  `mixed` when there is more than one, and the unfiltered view says on screen
  that it is pooling paths at all.
- **A directional feature must be signed toward the trade.** `cvd_slope` and
  `book_imbalance` shipped raw in schema 1 and were split with a single "higher
  is better" rule, which scores every SHORT backwards — a falling CVD is the dip
  being sold, bad for a long and exactly what a short wants. The delivered book
  is ~50/50 by side, so the error did not show up as an empty column; it just
  made both features look like noise. They are `_aligned` from schema 2 on.
- **Say how many cells you drew.** "Best of N" is not a fact about the winner
  until N is on screen — the top row of a long table beats a coin flip by
  construction. The page prints the count and names
  `FAILED_AUCTION_RECLAIM` (+0.846R on three rows, CI [−1.00, +2.00], promotion
  requested within the day) as the standing example.

**Route ordering, paid for on the first cut:** `signal_detail` registers
`/signals/{signal_id}`, which matches any `/signals/<literal>`. This page was
included *after* it, so requests 404'd while its route object sat in `app.routes`
looking perfectly registered — the debugging cost was entirely in trusting the
route list over the request. Every literal page under `/signals/` must be
included **before** `signal_detail.router`; `tests/test_entry_features.py`
asserts the ordering in `app/main.py` as well as the live request.

## `/signals/structural-snap` — two arms, and only one of them is knowable

Added 2026-08-04 (engine `src/structural_snap.py`) for the owner's question
*"what actually price action is, are we using it?"*. The audit answer: the
engine reads structure into its **score** (SMC sweeps/MSS carry 25 of 100
points) and almost never into its **triggers** — ~82% of the enqueued book is
MA/indicator-triggered, `MOVER_TREND_PULLBACK` alone being 59% — and **not at
all** into its targets, which are fixed R-multiples off the stop distance.

A repair for exactly that had existed in `structural_levels.py` since it was
written, and `build_channel_signal` called it. It never ran: the call sat behind
`candle_highs is not None` and no caller in the engine has ever passed that
argument, while the branch's comment read *"shared by EVERY evaluator that
passes candle arrays"*. Dead twice over — every evaluator overwrites
`sig.stop_loss` / `sig.tp1` on the line after that helper returns.

**The design constraint this page exists to respect: the two arms are not
equally knowable.**

- **TP1 arm — fully decidable.** The snap moves TP1 *nearer only*, and
  `max_favorable_excursion_pct` records how far the trade ran before its close.
  So a nearer target was reached iff `MFE >= its distance`, with no ordering
  ambiguity and no refused bucket beyond rows that never joined an outcome.
- **SL arm — partly decidable, and the residue is biased.** A *wider* stop on a
  loser asks whether price would have come back, and the walk ended at the stop
  (`undecidable_truncated`). A *tighter* stop on a winner asks whether the
  drawdown preceded the target, and MFE/MAE carry no ordering between them
  (`undecidable_ordering`). The two are **never pooled**, because they remove
  opposite ends of the distribution — dropping them silently leaves a
  loss-selected sample on one side and a win-selected one on the other, and a
  loss-selected sample is worse than no sample because it looks like an answer.

**There is deliberately no combined figure**, and a test asserts the key does
not exist. One number over both arms would move with the SL arm's refusal rate
rather than with the mechanism. Same rule as `/signals/sar-live`'s two fills and
two denominators, arriving from a third direction.

Other rules the page carries:

- **The decidable fraction sits beside every delta**, not in a footnote.
- **The baseline is measured on the rows the arm scored**, never over the whole
  ledger (#90, again).
- **`unchanged` is counted apart from every refusal.** A row where no level fell
  inside the search band is a rule that changed nothing, and a rule that changes
  nothing has not been tested however good its delta looks.
- **MFE/MAE are tick-sampled, not intrabar** — `trade_monitor` updates them on
  mark-price ticks, so a touch between ticks is not recorded. Every "the level
  was reached" verdict is therefore conservative: this lane can under-count
  rescues and can never invent one. The bias points *against* the snap, which is
  the safe direction for an adoption decision, and the page says so rather than
  presenting the count as exact.
- **Level provenance is on screen, because the two generators differ in
  standing.** A swing is a price the market traded and rejected; a round number
  is injected by us on an **absolute** grid — 0.2% wide at $50,000 and 20% wide
  at $0.05, where it cannot fall inside any stop band. An all-`swing` column at
  sub-cent prices is the grid being inert, not round numbers being unhelpful,
  and `round_step_pct` is what distinguishes the two.
- **Refusals are named, never pooled into "no data".** `tf_unknown` means a new
  evaluator has no declared trigger timeframe and is being refused rather than
  snapped against the wrong timeframe's structure; `short_series` is the buffer;
  `no_candles` is the store. Different fixes.
- **The mode is read off the rows** (`apply_mode`), never mirrored from a copy of
  the engine's flag registry.

**The same page carries a second, wider defect from the same audit.**
`Scanner._get_primary_timeframe` was `return "5m"` for **every** channel since it
was written — a constant wearing a lookup's docstring — and **six** money-path
consumers read it: continuation-sweep evidence (the 25-pt SMC dimension), the
VWAP extension gate, the OI + funding gate, cross-timeframe volume divergence,
the chart-pattern confidence bonus (the 10-pt Patterns dimension), and the volume
inputs to the composite score. Every one was therefore computed on 5m bars for
setups that do not trade 5m — MVRTP (~59% of the book) is 15m, as are MVAVW /
MEAN_REVERT / RANGE_FADE; MA_CROSS is 1h and WHALE is 1m.

The census panel carries two rules the page must not lose:

- **The denominator is signals, not resolutions.** Six consumers call the
  engine's resolver per candidate, so its own counters run ~6× the signal count.
  A book fraction taken from them would be inflated sixfold and look entirely
  plausible. The panel reads `score_tf_mismatch`, stamped once per row.
- **It says how much of the book is affected, never how much better it would
  be.** Five of the six consumers run *before* the stamp, so they decide whether
  a candidate is in the ledger at all — anything measured from these rows is
  survivorship-biased by construction, and pricing the correction properly needs
  a shadow gate chain. That limitation is on screen, not in a footnote.

**A `str`-typed runtime tunable needed plumbing in two places, and both failures
were silent.** The per-path allow-list renders through `control.html`, which had
one numeric branch for everything non-bool — untypeable. And `/control/tunables`
skips empty form values (right for an untouched number field), so `""` could
never be sent: an allow-list that could be added to from ops and never cleared,
which is the one state a money-path switch must not be in. `_str_keys` is the
companion to `_bool_keys` and fixes the second half.

## Recorded vs reconstructed — the line `/track-record` must not cross

Added 2026-07-28 (#98) for the owner's paper-trading problem: per-user paper books
start empty, so a new subscriber waits a week to a month before their own book says
anything, while the engine has recorded every closed signal all along.

`/track-record` is the **recorded** surface. Every row is a signal the router
confirmed, tracked forward in real time by `trade_monitor`, written at its terminal
transition. The Profit tab's `free_run` / `dark_signals` / `exit_backtest` are
**reconstructed** — they replay candles and rebuild an outcome after the fact.

**Never put a reconstructed number on `/track-record`, and never merge the two into
one figure.** The owner ruled out backfill explicitly. Counterfactuals are optimistic
(~0.38R measured, see the engine's `CLAUDE.md`), and a reconstructed result wearing a
track record's name is the single most dangerous artefact this repo could produce —
it is the number a subscription decision would rest on. There is a route test
asserting the page still says "recorded, not reconstructed"; copy is part of the
measurement.

Rules the page carries, all ports rather than inventions:

- **Money leads and nothing here divides by a stop (2026-08-03).** This page led with
  R for its first six days, and **R described 6% of it**: 421 of 448 trades in the
  owner's 30d window carried no `sl_distance_pct_at_entry`, so `−5.17R total /
  −0.192R avg / 26% win (7W/20L)` were computed on 27 rows while the `avg_pnl_pct`
  beside them covered all 448 — and the page never said the two described different
  populations. The general rule was already written above (*"PnL % leads; R is the
  bridge"*, 2026-08-02) and this page was simply the last one not converted; the
  owner caught it. Here R is not muted but **gone**, because the two surfaces that
  need the bridge — the Strategy Lab and the edge matrix — are elsewhere, and a
  denominator 94% of the rows cannot supply is not a bridge, it is a hole. The page
  says on screen why it has no R; a route test asserts no R *figure* renders.
- **A portfolio percentage is fine once the size is an INPUT.** The old rule forbade
  one because "it needs an assumed position size, and `MAX_SAME_DIRECTION_GLOBAL=3`
  means two users get different fills". That objection is about an **assumed** size.
  The owner now types the amount (default 100 USDT **notional** — the same thing the
  engine's `raw_qty = notional / entry_price` means by it, so no leverage is
  invented), and the page states the assumption beside the number instead of hiding
  one: every delivered signal taken, fixed size, no compounding. The fill-count
  caveat survives as copy, because it is still true.
- **Charge the fee, and say what it is.** The owner's 30d window is **−$3.21 gross**
  at $100/signal and **−$34.57** once a 0.07% round trip is charged — the cost of
  trading is ~10× the edge, so a gross-only figure answers the wrong question, and no
  surface in this repo had ever shown it. The rate is an input (default 0.07 = Binance
  USD-M maker 0.02% in + taker 0.05% out); gross and fees render beside net so the
  split is readable; `Best`/`Worst` stay gross so the fee is not subtracted twice in
  the reader's head, and the table says which columns are which. This is the repo's
  own *"say whether an R is gross or net"* rule, finally applied to money.
- **"Can I hold it" is a concurrency question, not a PnL question.** The balance
  input reports the **required** balance — peak concurrent positions × amount, from a
  sweep over each trade's entry and close — rather than simulating which signals a
  smaller balance would have skipped. Skip order is a modelling choice that can
  flatter or hurt the number, and so is compounding; both were declined explicitly.
  A row with no entry stamp is **named**, never assumed simultaneous (which overstates
  the requirement) or sequential (which understates it).
- **Refuse, don't clamp — and name the reason.** A row with no readable `pnl_pct` is
  counted in the trade count, excluded from every money figure, and the shortfall
  stated. The geometry-stamp split survives *only as an engine-health line*, labelled
  "affects no number on this page": `no_geometry` (stamped by today's engine and still
  unusable — a producer fault that does **not** age out) is this repo's only detector
  for that fault, and dropping it with R would have lost it silently. It stays counted
  apart from `awaiting_engine_stamp` (closed before the field existed, shrinks on its
  own) because pooling them reports a live fault that is not happening.
- **Bucket by CLOSE time.** A day's PnL is the PnL realised that day; bucketing by
  entry credits Monday with a trade that closed Thursday.
- **A window boundary is not a bucket boundary, and a part-period must never render
  as a whole one (2026-08-03).** `resolve_range` returned `now - N days` — a
  *moment* — while `bucket_rows` groups by **calendar day**, so the oldest bucket of
  every rolling preset held only the tail of that day and looked exactly like a
  complete one. On the owner's own export `window=1d` showed `2026-08-02` as
  **+12.29% over 3 trades, 3W/0L**; the day was **−0.40% over 11, 4W/7L**. The window
  had removed 8 trades, 7 of them losers — **the sign flipped**, and the owner read
  the row as "yesterday was good". Presets now snap to midnight UTC, so a day is the
  whole day whatever window contains it, and the bucket count is unchanged.
  Snapping days is **not** snapping weeks or months (a 7d window does not begin on a
  Monday), so `bucket_completeness` ships anyway and is the guard against a future
  `resolve_range` regression. Its two states are never pooled — `window_cut` (the data
  exists; **widen the window**) against `in_progress` (the period has not finished;
  **wait**) — because the reader's next move differs, and both stamps ride into the
  CSV, since a spreadsheet is exactly where a part-period gets averaged in. The
  explanatory note renders whether or not any row is flagged.
- **Say which day the date means.** Every figure here is UTC — the engine is UTC end
  to end and ops ports its clock rather than inventing one, so an ops day and an
  engine day are the same day. But a UTC day ends at **05:30 IST**, so a trade closing
  19:48 UTC is 01:18 the next morning locally and reads as "yesterday" on screen. Every
  bucket label carries `UTC` and the footer names the local rollover
  (`OPS_LOCAL_TZ_HINT`, display only — it re-buckets nothing). A date with no zone is
  the same class of omission as a percentage with no denominator.
- **The row cap is a render bound.** The per-trade table caps at 500 *after* every
  filter and after sorting, and says when it bit; the per-trade CSV is uncapped,
  because a truncated export is #97 wearing a download button.
- **This page and the Lumin app's "YOUR PAPER P&L" are different books and must never
  be reconciled.** Traced 2026-08-03 after the owner compared them: the app card reads
  a **per-user paper book** (`execution/paper_book_registry.py`) that starts empty at
  enrollment, applies per-user symbol/path/regime prefs and a per-user RiskManager on
  top of router delivery, sizes at `min(equity × 2%, $100)` — ~$20 on a fresh book,
  **compounding** — and books each TP-ladder partial on its own day. This page is every
  delivered closed signal, pooled, at a fixed notional the owner types, one blended
  `pnl_pct` per row. Different population, different sizing, different exit accounting.
  Do not "fix" a disagreement between them.

`entry_regime` arrives from engine #817 and **cannot be backfilled** — the regime at
entry is knowable only at entry — so records closed before that deploy render as their
own `UNPLACED` bucket rather than being folded into a real regime.

### Two rebased rows, and why neither is "the" real result (2026-09-26)

The entry-fidelity panel carries a third row, **rebased, break-even at the
fill** (engine `entry_fidelity.be_at_fill_pnl_pct`, ported here and pinned
against the engine in `tests/test_entry_fidelity_page.py`).

**The first rebased row is right about levels and wrong about one outcome.**
It keeps every exit LEVEL and moves only the entry. A stop or a target rests
at an absolute price, so that is correct for them. A break-even stop rests
*relative to its anchor*: the book parks it at the stamped entry, while a live
position parks it at its own fill (`pretp_dispatcher`: `entry_price_filled`).
So the first row books every drifted scratch as a loss of the whole drift,
which no user takes.

On MVRTP longs with drift ≥ 0.5%, that reads **−0.29% rebased and −0.05% at
the fill**. A 1m-tape replay with live break-even semantics put the same rows
at −0.03% to −0.08% (360-v2 `docs/LONGS_RESEARCH_2026_09_26.md` §11).

The second row is still an approximation. A live position's break-even also
*arms* from its fill, so on a drifted trade it arms later, and some scratches
would have ended elsewhere. Hence three rows, one population, no blend. This
is the both-fills rule arriving at a third surface.

**The admission filter and split live on this page** for the same study
(core pairs vs promoted movers). `UNSTAMPED` is its own option, never folded
into `CORE`, and every selector counts with every filter but its own.

**One pointer rotted here.** This port's docstring named
`tests/test_entry_fidelity_contract.py` as its guard, a file that never
existed. The real contract tests sit in `test_entry_fidelity_page.py`.
A pointer to the guard is part of the guard: grep it, don't trust it.


## `/diagnostics/data-intake` — the price-action lane card

Added 2026-08-06, one PR **after** the census it renders, which is the whole
lesson. Engine #889 shipped `_price_action_lane_report()` and a PR body saying
*"`/api/data-intake` now carries the refusal mix"*. Both true. This page rendered
nothing for it, so the owner — who had just asked why the lane produced no
signals — opened the page the answer was supposed to be on and found no such
card.

**A field one repo writes and no repo reads is #817 with the arrow reversed, and
it is harder to catch**: the producing side's test passed, because it asserted
its own function's return shape. That is a mock asserting your assumption back at
you one repo short of the reader. It is now pinned on the producing side by
driving the real assembler.

Rules the card carries:

- **The block is nested under `derived`, and the first cut read it off the top
  level.** The ops fixture agreed, because a fixture chooses a location and then
  agrees with you about it — every test green over a card that would have
  rendered `NOT REPORTED` against the real engine. `zone_distance_atr` with the
  path wrong instead of the field.
- **The classification is COPY, not a mirror of the engine's reason list.** The
  table iterates **the engine's payload** and looks each reason up in
  `LANE_REFUSAL_COPY`; a reason ops has never heard of renders under its raw name
  badged `unclassified`, never dropped and never silently bucketed. Iterating
  ops' own keys would be silent by construction on the next reason —
  `MEASUREMENT_SUFFIXES` wearing a third hat.
- **Four classes, because they have four different next moves.** `fault`
  (`no_levels` / `short_series` / `bad_geometry` — the lane is blind, ours to
  fix) · `coverage` (`no_footprint` — Phase 2b does not reach the symbol) ·
  `market` (`no_sweep` / `delta_opposed` / `no_opposing_target` /
  `rr_below_floor` — not on offer, or offered and failed its own test) ·
  `throttle` (`cooldown`). Pooling any two into "no signals" is how a page
  reports a fault that is not happening.
- **`cooldown` is not a refusal and must never sit in `market`.** It means a
  setup *was* found and deliberately not stamped, so a non-zero count is
  **positive evidence the lane fires**. Bucketed with `no_sweep` it reads as a
  quiet market when it was us throttling — #816 arriving from the display side.
- **Emission is not the health signal, and the card says so.** The trigger is
  rare by design: zero rows is a quiet market. A card that reads three stamped
  rows as a fault teaches the owner to ignore it.
- **The denominator is evaluations, never rows.** Dividing refusals by emissions
  puts a rare-by-design numerator under a rare-by-design denominator.
- **A missing block reads as an old engine, not a quiet lane.** "Blank needs a
  cause before it gets a caption" — the two states have different fixes and the
  conflation is the defect this card repairs.

## `/signals/price-action` — the lane's own page, and why it is not a purge

Phase 5's surface (engine `src/price_action_lane.py`). Every row is a signal the
engine generated **from structure alone** and diverted before the queue.

**Two pages were both called "Price action" and only one was reachable**
(2026-08-06). The label sat on `/signals/structural-snap` — the SL/TP1 geometry
repair, a different mechanism — while this page had no nav entry at all and set
`active: "signals"`, the *Feed* tab's key, so the Feed pill lit up on a page that
was not the feed. `tests/test_nav.py` now derives the requirement from the route
decorators and parses `base.html`'s NAV literal: a new literal page under
`/signals/` fails CI until it is linked, no two labels or active keys may
collide, and every destination is driven as a real request. **A hand-maintained
nav is a floor** — the `is_tradfi_perp` rule wearing a fifth hat.

### Filter, do not purge

The owner asked whether clearing the rows written before a stamp existed would
make the data clearer to estimate from. **It would have taken the closed book
from 74 rows to 12.** Those rows lack `entry_regime` and `level_source_tf` and
carry a perfectly valid `pnl_pct` — they cannot appear in a *split* and they are
most of the *evidence*. Precision comes from n, so a purge makes the estimate
smaller, not clearer.

And the splits were **already** clean: `unstamped` is its own bucket and is never
folded into a real one, so it cannot contaminate a cell. The only place those
rows pool is the headline, where pooling is correct because PnL is valid on every
row. Same call `/track-record` already makes with `UNPLACED`.

So the page filters instead:

- **Four stamp states, not two.** The level provenance and layer 1 shipped about
  an hour apart, so rows between them carry one stamp and not the other.
  `full` / `partial` / `none` — that middle population is real and is exactly the
  set a reader wonders about.
- **Each selector's counts are measured with every filter applied EXCEPT its
  own** (#90/#91). A selector applied to its own counts makes every option read
  *"n = whatever I picked"*.
- **Every panel recomputes on the filtered rows**, and the table cap applies
  **after** filtering (#97) and says on screen when it bit.
- **The export is uncapped and shares one loader with the page**, so the download
  can never describe a different book than the screen — a truncated export is #97
  wearing a download button. `stamp_state` rides on every row, because a
  spreadsheet is precisely where two populations get averaged into one.

### Layer 1 — the split the lane exists to be judged on

§1 of the program doc defines this lane's trigger **relative to the prevailing
trend** (a break with it is a BOS, against it a CHoCH). The lane reads location,
trigger and confirmation and has **no context layer**, so it takes both
identically. Both timeframes render side by side and are never pooled: the
scanner classifies on 5m and the lane triggers on 15m, and a 15m downtrend with a
5m bounce is exactly the setup this lane keeps buying.

The regime label set is **not** enumerated here — the engine's detector owns it,
and a list kept in ops is silent by construction on the next label.

### Read n first, and say how many cells

`FAILED_AUCTION_RECLAIM` (+0.846R on three rows, CI [−1.00, +2.00], promotion
requested within the day) is the standing example of what reading a thin cell
costs. **Nothing on this page asserts a fixed book size** — two sentences here
did, and both had outlived their data within a day (*"the whole closed book is
under 50 rows"* printed above 462; *"expected to be almost all unstamped today"*
above a book 16% unstamped). Every count on the page derives from the rows.

### Layer 1 — Context, the layer the lane did not have (2026-08-07)

Added with engine #897, for the owner's question *"why don't we make them
meaningful signals first"*. The answer was not a better filter over the stamped
columns: **§1 of the program doc defines price action as a four-layer read and
the lane had three.** Location (LevelBook), Trigger (sweep + reclaim) and
Confirmation (footprint delta) shipped; **Context never did**, while the engine's
`volume_profile.py` had computed POC and the value area all along.

A sweep + reclaim is a **failed break**, so it is mean reversion: it pays in
**balance** and traps in **imbalance**, and **those two states have an identical
layer-2/3/4 signature**. That is why every column on this page read like noise —
the discriminating variable was not in the data at all.

Rules the two panels carry, each one already in this file arriving from a new
direction:

- **`unstamped` is its own bucket** and the stamps are **not backfillable** — the
  value area at entry is knowable only at entry. The table is ~100% unstamped the
  day it ships and the copy says to expect that, because a blank needs a cause
  before it gets a caption.
- **The shadow rule says which half of its cutoff is fitted.** "Inside the value
  area" is the value area's own 70%-of-volume definition and predates the lane;
  *which* layer-1 conditions to combine was chosen while looking at this book. So
  its first number is a hypothesis this window **generated**, not one it tested.
  The owner asked for it knowing that — the panel says it anyway, because the
  next reader was not in that conversation, and a route test asserts the word
  stays on screen.
- **Three buckets, never two**, with the **abstain fraction printed first**;
  folding rows whose layer 1 never computed into `keep` is how a rule takes
  credit for rows it never filtered.
- **The baseline is the whole book and does not move** with the rule's coverage
  (a test pins it); the *decided* population is published beside it so a rule
  that abstained on most of the book cannot read as one tested on it.
- **`vp_poc_room_pct` is signed toward the trade**, so positive always means
  "POC is ahead of *this* trade". Raw distance flips for longs — PUMPUSDT's first
  live row reads `+0.631%` where raw would read negative.

### Concentration: the move key cannot see a trending symbol

`concentration()` keys on `symbol · side · entry`, which is right for one sweep
re-stamped at one price and **structurally blind to a moving symbol** — a trend
hands out a new entry every time. On 2026-08-07 it read `1.12 rows/move` and
*"largest single move = 1.0% of all rows"*, i.e. *concentration is not a problem
here*, over a book where **BEATUSDT whipsawed 24%, the lane bought reclaimed
support ten times, none won, and the worst nine formed one 4.5h run worth −85.71%
against a whole-book net of −78.25%**. Removing that one run read +7.46%: *the
sign of the verdict was one episode.*

The episode panel sits **beside** the move panel rather than replacing it — they
answer different questions — and **nothing de-duplicates**, because that
judgement is the reader's and counting silently is what the panel exists to stop.
#816 (*a throttle on rate is not a throttle on evidence*) arriving at the display
side.

### A flat expiry is not a loss

The engine scores `EXPIRED` at **0.00%** — a walked window in which neither level
was touched. `losses = n_closed - wins` swept every zero into the loss count, so
the page read `115W / 347L` where the book was `115W / 267L / 80 flat`, and 25%
where the rows that actually resolved to a level read 30%. Both denominators are
published and neither is called *the* win rate; a flat row still pays its round
trip, so it stays in the money figures. "Three buckets, never two", arriving at
the win-rate line.

## `/signals/ai-governor` — the panel that shipped WITH its lane (2026-09-02)

Engine side: `src/execution/ai_governor.py` and
`docs/PLAN_AI_TRADE_GOVERNOR.md` in 360-v2. A model critiques already-open
positions on the signal's own bar clock and may answer only `MAINTAIN`,
`ADJUST_TP`, `ADJUST_SL` or `PANIC_CLOSE`. It ships with the measurement flag
**ON** and the effect flag **OFF**.

**This page shipped in the same session as the lane, which is the only new
thing about it.** Every previous dark lane in these repos shipped its panel
late or not at all — `structural_veto` read `UNREADABLE, 0 stamped rows` from
the day it shipped, and `/signals/price-action` and `/signals/structural-veto`
both landed with no nav entry, reachable only by typing the URL. "Measured but
nowhere to look" is an unfinished change, and the fix is to write the page
first, not to remember it later.

Rules it carries, each one already in this file arriving at a new lane:

- **Ops computes nothing about the governor.** Everything is
  `read.ai_governor` through the diagnostic catalog, assembled in the ENGINE
  container. The api process has never evaluated a candidate and cannot see the
  arms or the position index, so a locally-assembled version would report a
  healthy zero — `INDEX COLD`, and the promotion census before it.
- **Refusals and throttles are separate tables.** `cooldown` means the lane
  found an arm it was willing to evaluate and deliberately did not: positive
  evidence it is running. Pooled with the refusals it reads as a blocked
  governor, which is #816 arriving from the display side. The engine counts
  them apart; this page renders them apart.
- **The refusal table iterates the ENGINE'S payload**, and looks each sentence
  up in `REFUSAL_COPY`. Iterating this page's own keys would be silent by
  construction on the next reason the engine adds — `MEASUREMENT_SUFFIXES`
  wearing yet another hat. A reason ops has never heard of renders under its
  raw name badged `unclassified`.
- **There is no blended cross-arm figure, and a route test asserts none
  appears.** Three of the four arms are decidable from the closed-signal record
  and one is not: a *wider* stop on a loser asks whether price would have come
  back and the walk ended at the stop; a *tighter* stop on a winner asks
  whether MAE preceded TP1, and MFE/MAE carry no ordering between them. One
  number over all four would move with the SL arm's refusal rate rather than
  with the mechanism.
- **`panic_armed: false` is a rendered STATE, never an absent row.** That arm
  refuses outright while its position ceiling is 0, and a missing row would
  read as an arm that is simply quiet. Same for the daily USD cap, which is
  deliberately unset at ship: the page says "unset — the call-count bounds are
  what hold" rather than showing nothing.
- **Four lane states, not two.** `off` / `not_configured` / `measuring` /
  `enforcing`. "Measuring but no provider key set" is the state this lane
  actually ships in, and it is neither working nor broken — collapsing it into
  either sends the owner to fix the wrong thing.
- **The served model is rendered beside the requested one.** Gemini rotates
  aliases, so the ledger stamps what the provider says it SERVED; a rotation
  then shows up here as a population split instead of as drift nobody can see.

**The contract test drives the real engine assembler**
(`tests/test_ai_governor_page.py` imports `build_diag` from the engine repo and
asserts every key this page reads is one the engine actually publishes). A
fixture chooses a location and then agrees with you about it — that is
`zone_distance_atr` with the shape right and the path wrong, and the
price-action lane card repeating it one repo out.

**One environment note, because it cost twenty minutes.** `requirements.txt`
pins `fastapi==0.110.0` / `jinja2==3.1.3`. Installing anything newer makes
`starlette`'s `Jinja2Templates` raise `TypeError: unhashable type: 'dict'` on
every render, and **every existing page test fails identically** — which reads
exactly like "I broke the app". Check a page you did not touch before believing
that.

## `/signals/ai-governor` — the paired card, and the panel above it that points the other way (2026-09-09)

Owner, from a guest session: *"how can we edge AI governor vs engine now
exits"*. The page could not answer it, and the reason is structural rather than
a missing panel: while `AI_GOV_APPLY_ENABLED` is off, **every recorded outcome
IS the MAINTAIN counterfactual**, so for the SL and panic arms the
closed-signal record says what happened *without* the intervention and is
silent on what acting would have produced. `read.ai_governor_scorecard` says
exactly that (`arm_undecidable_while_dark`) and refuses to guess.

**The panel it DID have points the wrong way if read as an endorsement, and
that is the lesson worth keeping.** Selection reads **+2.499%** net over the 47
theses the governor wanted to touch against **−0.521%** over the 219 it left
alone — correctly labelled *not an effect estimate*. But the only arm the model
ever chooses is `ADJUST_SL`, the menu is tighter-only, and **37 of those 47
were winners**: applying the arm could only clip them. **A label is not a
defence.** When a page publishes a comparison it says is not causal, work out
which way the causal version would point and say so — the reader who skips the
caption gets the sign wrong, and the caption is the only thing stopping them.

`read.ai_governor_paired` is the answer, and it is a **third** diag call on this
page. Each arm walks two exits over one set of bars: the geometry a verdict
edited, and the geometry the evaluator shipped, frozen at open. Paired per row,
so there is no population to select.

Rules the card carries:

- **Three classifiers, three shape keys, and that is not duplication.**
  `classify` keys on `measure_enabled`, `classify_scorecard` on `coverage`,
  `classify_paired` on `paired`. Running one payload through another's
  classifier grades a healthy lane as an engine predating the page — the
  shape-vs-path defect this file already records twice, and it was one line away
  a third time. The transport rules (`ok` present ⇒ the engine answered; `error`
  present with no `ok` ⇒ ops' own client failed, **by key presence, never
  truthiness**) are shared, because `str(httpx.ReadTimeout())` is `""`.
- **Read `agreement_violations` before any mean, and it renders whether or not
  it trips.** A `MAINTAIN`-only signal edits nothing, so its two walks are
  *required* to agree exactly; anything above zero means the control is not
  independent of the treatment and every delta above it is suspect. Violations
  render as rows, not as a count — a check that appears only when it fires
  teaches the reader that its absence means "fine" when it equally means the
  check stopped running.
- **`unpairable` is named, never pooled into one "excluded" count.** A broken
  walk and an ordinary still-running trade have different next moves, and a
  baseline that quietly stops resolving does not empty the page — it shrinks the
  paired population while every column above still renders. The table iterates
  **the engine's payload** and looks the sentence up; a reason ops has never
  heard of renders badged `unclassified`.
- **Per arm, never pooled**, and every arm renders whether or not it has fired.
  One number across three mechanisms would move with whichever fired most, and
  two of the three have never fired. A missing arm reads as one that never
  fired, and those are opposite facts.
- **No round trip is charged to a delta** — both sides are one entry and one
  exit on the same notional, so an identical fee cancels exactly in the
  difference. The absolute columns are gross and say so.
- **A switched-off lane says so**, and an empty edits table renders its cause
  rather than vanishing: the counters are per-boot, so "no verdict since boot"
  is the ordinary case on a fresh deploy *and* what a broken hook looks like,
  and the page names how to tell them apart.
- **The contract test drives the real engine assembler** (`_engine_paired()`
  imports `ai_governor_live.build_diag`) and asserts `paired` is **nested**,
  including that its keys are *not* at the top level. A fixture chooses a
  location and then agrees with you about it — the price-action lane card
  rendered `NOT REPORTED` against production with every ops test green.

**The fixture had to learn the third key, and until it did the card silently
rendered its not-reported branch under every test on the file** — the default
fell through to the lane payload. A fake that returns one payload for several
keys is the same defect as a fixture that chooses a location.

**One assertion rotted while I was writing this, and it went red rather than
green — which was luck.** `test_the_scorecard_leads_with_coverage_not_with_a_delta`
split on the bare word `"Scorecard"` and took the last occurrence, silently
assuming the word appears once. The new card's copy refers to the old one by
name. Narrowed to the card's own `<h2>` heading rather than deleted, and the
general rule stands: **a substring assertion of that shape can just as easily
start passing over the wrong region.**

## `/signals/governor-live` — a third mechanism, and the binaries it exposed (2026-09-09)

Owner: *"make AI governor a separate mechanism / signal fired / live continues
as usual / but AI reviews it, make adjustment if needed and also cancels signal
if not worthy / and runs in ops real like signal (how actually SAR live
happening)"*.

**"Like SAR live" is an argument for the SAR-live handler**, and that is most of
the value: what makes that page worth reading is not its level function but six
sessions of guards behind the arms it renders — the stale-anchor refusal (#836),
the per-advance replay guard (#846), the regressed-vs-rolled-off split, the
per-arm freshness stamps (#835/#108), the two fills and the two denominators. A
second page would have re-derived all of it, which is the *"a measurement lane
does not need a resolver"* rule arriving at the display layer.

**But this mechanism is not a trailing stop, and forcing it through handover
prose would have been correct numbers under false sentences.** SAR and the
chandelier *govern*: once onside they cancel the signal's own stop and own the
exit from that bar. The governor never does — its `onside` is permanently
`False`, the engine's geometry stays in force for the arm's whole life, and a
verdict only *edits* it. The engine publishes that as `governs` /
`edits_geometry` on the mechanism manifest, and **every branch on this page keys
off those flags rather than off the mechanism's name** — a membership list is a
floor. The flags are **tri-state**: an engine predating them sends neither, and
`None` keeps the original wording, because defaulting to `False` would rewrite
SAR's page into the governor's and defaulting to `True` would assert handover
over a mechanism that never hands over.

So the handover columns, the alignment split and the risk-parked denominator are
**absent rather than empty** — they are questions this mechanism cannot be
asked, and a blank in a column that cannot apply reads as missing data.

### The third member is what exposed the binaries

Four `X if key == 'sar' else Y` expressions, each correct while there were two
mechanisms and each silently wrong the moment there were three. None would have
crashed:

- the **mechanism selector** was two hardcoded buttons whose second was selected
  by `key != 'sar'` — so the ATR-trail button lit up on the governor's own page,
  a selector lying about where you are;
- the **nav token** (`"sar_live" if mechanism == "sar" else "atr_live"`) lit the
  ATR pill, which is what *"Price action"* cost in #889;
- the **cross-link** offered "the other mechanism", singular, and sent the third
  to SAR's page — a cross-link that lies is worse than none, because a reader
  follows it;
- the template's mechanism explainer had the chandelier in its `{% else %}`, so
  the governor rendered ATR prose **with `mult` defaulted to 3.0** for a
  mechanism that has no such parameter.

All four are now derived from the registries. The general form: **a two-member
special case reads as a total function until a third member arrives**, and the
tell is an `else` that names one member rather than handling the remainder.

### The lane that does not exist, and a truthiness bug in the guard for it

There is deliberately **no dark governor lane** — it reviews positions the
engine actually opened — so `(governor, True)` is absent from `TRAIL_ARM_FILES`.
That absence needed its own state: falling into `unavailable` told the reader to
*"check SAR_LIVE_SHADOW_ENABLED"* for a file nothing will ever write, which is
`/invalidations`' WRITER STALE and `/dark-signals`' hardcoded ban cause arriving
a third time. `no_such_lane` says nothing is coming, and the lane selector does
not offer the tab at all — a control that can only refuse is indistinguishable
from a broken page.

**The first cut of that guard was `if not provenance.get("file")`, and it broke
three healthy SAR tests.** `trail_arms_provenance` always sets `file` — to a
name or to `None` — so `None` means "no lane"; a dict that **omits** the key is
an older or partial one and says nothing either way. That is the 2026-09-03
`ok`/`error` rule verbatim — **tell states apart by key presence, never by
whether a shared key is truthy** — and it is the second time in eight days.

### "Cannot tell" was the wrong answer to a question with a definite one

The shared page asks *"which of these arms is actually being traded?"* and
renders `CANNOT TELL` when the engine does not report the governor's state —
correct there, and badly wrong here, because it implies uncertainty about
whether a model is moving a real stop. It is not uncertain:
`trail_governor.GOVERNABLE` is built from `trail_mechanisms.MECHANISMS`, and the
governor is **deliberately outside it** (`ARM_MECHANISMS` is what the arm engine
may step). The page says **NONE — AND NONE CAN BE**, and a test pins the
exclusion at both ends, because *a set named for what exists is read somewhere
as what is permitted*.

### Found by rendering, not by testing — for the fourth time

Two defects survived a green suite and one render caught both: the
`CANNOT TELL` above, and the copy asserting **"Four populations, four files"**
over a table that now holds five. The count is derived from
`TRAIL_ARM_FILES` now. **A constant asserting a property of a moving system**,
for the eighth time in these two repos, and this one was made false by the very
change that shipped beside it.

### The environment note bit again

`requirements.txt` pins `fastapi==0.110.0`; I had installed 0.141 earlier in the
session to clear an unrelated import error, and the whole suite failed on
`TypeError: unhashable type: 'dict'` inside Jinja — on a page I had not touched.
That is recorded above almost word for word, and I still spent a minute
believing I had broken the app. **Check a page you did not touch before
believing that**, and check the installed version against the pin first.

## The read-only door (`/guest`) — a second tier that can never write

Added 2026-08-06 (`docs/READ_ONLY_ACCESS.md`) for the owner's question: *"give
access to you to browse our ops page to load data … except control Panel, from
control I generate temporary code … and I can disable that access too"*. The
owner mints a short-lived code on **Control → Access** (`/control/access`); the
holder exchanges it at `/guest` for a read-only session; the owner revokes it
from the same page. Measured against the live nav, a holder sees 5 of the 6
groups (Control absent entirely) and 5 of 6 Diagnostics sub-tabs (Diag runner
withheld).

**The panel is its own sub-tab, not a card on `/control`.** Every other control
on that page writes to the *engine*; this writes to ops' own access store, and a
revoke sitting between the kill switch and auto-mode reads as an engine action.
It carries its own flash key for the same reason — two writers on one flash key
means an action can render its result on a page the operator did not come from.
The panel is itself owner-only and tested as such: a tier that could see the
grant list could mint itself another.

Rules, each of which is a rule already in this file arriving at the auth layer:

- **The scope table is TOTAL, because a deny-list is silent on the next page.**
  `guest_scope` classifies every registered route as guest-readable or
  owner-only, `tests/test_guest_access.py` derives that requirement from
  `app.routes`, and an unclassified route is denied at runtime. A deny-list
  would have handed tomorrow's ops page to every live code the day it shipped —
  `is_tradfi_perp`'s name list and `MEASUREMENT_SUFFIXES` wearing a fourth hat.
  When CI says "unclassified route(s)", classify it; do not delete the
  assertion.
- **"GET is safe" is false here, and the counter-example is load-bearing.**
  `/exit-backtest/run-now` is a GET link that starts a `docker exec` job on the
  production engine — deliberately, because a proxy was eating the form POST. A
  method-only gate hands a read-only guest a job trigger. The method check is
  rule 1 *and* the route table is rule 2; neither is sufficient.
- **Revocation is re-read per request, never trusted from the session.** The
  cookie carries the grant *id*; the grant is looked up on every request. A
  login-time check would make "I can disable that access too" true only once the
  cookie expired, which is not what the sentence means. Same shape as the
  engine-is-the-source-of-truth rule in the control doctrine: ops holds no
  authorisation state locally, it re-reads it.
- **The nav is filtered from the set the gate enforces**, injected as a Jinja
  global — not from a second list of guest-visible pages. A nav that mirrored
  the gate would drift, and the drift is invisible until somebody clicks a link
  that 403s. The fix for a drifting mirror is not a second mirror.
- **A refusal states its cause**, on the 403 page and in the audit row, and
  every owner-only entry carries a written reason (a test asserts none is
  blank). "403" with no reason is "blank needs a cause before it gets a caption"
  at the auth layer — the reader cannot tell *you may not* from *this is
  broken*.
- **The guest-side lockout must never reach the owner.** Ten failed codes closes
  `/guest` for fifteen minutes; `/login` is a different route and unaffected. A
  throttle that can lock the owner out of his own kill switch is a worse failure
  than the one it prevents.
- **Scope was fixed at read, and on 2026-08-19 it gained exactly one
  exception — argued, bounded and counted.** The original rule read *"a tier
  that can sometimes write is one whose blast radius has to be re-derived at
  every call site"*, which is true and is precisely why the exception is a
  **route allow-list rather than a scope parameter**: the blast radius is
  re-derived once, per named route, in writing, instead of at every call site.

  The owner asked for a session that can *"diagnosis everything and fix every
  error within that allowed guest mode"*. A pure-read tier cannot, so
  `GUEST_ACTION_ROUTES` names one route — the diagnostic console — with its
  reason recorded beside it. What made it admissible is not that it seemed safe:
  **its handler is incapable of doing anything a guest may not already do**,
  because it forwards a catalog *key* and the engine decides what that key may
  do. A route accepting a free-form target would not qualify however carefully
  written, and `test_the_action_allowlist_cannot_grow_silently` bounds the list
  at one so a second entry has to arrive with its own argument in the diff.

  The owner's security premise is worth keeping straight, because it is right
  about the threat it names and silent about this one: an IP-whitelisted,
  futures-only, no-withdraw key defeats a **stolen** key used from anywhere
  else, and says nothing about code running **on** the whitelisted host, where
  futures permission is not symbol-scoped. The exposure arbitrary execution
  would carry here is a **position**, not a withdrawal — which is the whole
  reason this is a catalog and not a shell.

- **The grep is not the check; acting on every hit is** (paid for the same day).
  This file already says *"when a diff changes an invariant, grep the suite for
  the invariant's old words and read every hit as a reviewer, not as an
  author."* I ran that grep, found
  `test_every_mutating_route_is_owner_only`, quoted its body — whose docstring
  literally called an unlisted write route in the guest set *"a live
  contradiction waiting for rule 1 to move"* — and then shipped without
  touching it. CI caught it, which is the system working, but the guard existed
  to be read and I read it and stopped.

  Two hits beyond the test were still outstanding when CI failed, and the
  second is the one that mattered: `/control/access` told the owner a code
  *"cannot issue any write"* **at the moment he mints one**. A grant's own
  description going stale is worse than a stale panel caption, because it is
  the sentence a security decision is made from. Finish the grep before the
  push: the list of hits is the checklist.

## The 2026-08-06 panel surf — what reading every page found

The owner asked for a pass over all the panels. Fetching all 26 and looking at
what they *rendered* — not at what their code intended — turned up four defects,
three of which were invisible to the suite by construction, because **a
paragraph, a caption and a page size are none of them assertions.**

- **Two dead pages, for four days.** `/signals/sar` and `/sar-exit` both read
  UNAVAILABLE — *unexpected ledger shape* — beside an mtime updating every few
  minutes. The engine writes this ledger through
  `suppression_audit.SuppressedCandidateStore`, which it **shares** with
  `suppressed_candidates.json`; when that store gained a schema-2 envelope on
  2026-08-02 to carry the suppression audit's eviction counts, *this* file
  changed shape with it. **A schema bump made for one consumer silently changed
  the file of another** — #817's class at the level of the container rather than
  the field, and the tell was in the writer, whose loader carries a comment
  explaining that a bare list is the pre-schema shape. The producing side knew
  there were two shapes; no reader here was told. `_unwrap_records` takes both,
  and a loader error still passes through untouched, because *could not read*
  and *shape I do not know* have different fixes.
- **A caption that named a benign cause for a state with another one.** Over
  that UNAVAILABLE badge sat the words *"An empty ledger here means off, not
  broken."* The ledger was neither empty nor off. This is "blank needs a cause
  before it gets a caption" broken from the caption's side, and it is worse than
  a bare blank, because it sends the reader to a switch instead of a parser. The
  caption now follows the state.
- **An alert page describing a delivery path it did not have.** `/alerts` said
  *"Telegram is unavailable — check it regularly; there is no push."* Both
  halves false: this file has carried the *Telegram is not banned* correction
  since 2026-07-25, and FCM push shipped in Phase 4. Together they told the owner
  that this page was the only way he would ever learn about a naked position —
  **the one direction an alert surface must never be wrong in.** The page no
  longer asserts a path; it reads whether push is armed (service account **and**
  a registered device) and names which half is missing. Note the fix's own trap,
  caught mid-edit: replacing it with *"the agent pushes these"* would have been
  the same defect with the opposite sign, since push is disabled-safe and a
  missing service account makes every send a silent no-op.
- **A 3.9 MB table, 62% of it saying nothing.** The Strategy×Context matrix
  rendered all **9,261** cells, of which **5,766 read INSUFFICIENT_DATA** — a
  cell under `EDGE_MIN_SAMPLES` carries no verdict by construction. Nothing was
  wrong with any number; the page was simply unreadable, which for a surface
  whose whole job is to be read is the same as being broken. The default is now
  the cells that carry a verdict, capped at 400 as a **render bound** applied
  after the split and the sort (#97's rule, unapplied on this repo's biggest
  page), with the counts and the cap on screen, `?show=all` to restore them, and
  the CSV uncapped. Two things it deliberately does not do: **the sort is by
  evidence, not by edge** — sorting by edge puts the best-looking cell of
  thousands on the top line, and "best of N" is not a fact about the winner
  until N is on screen — and **every other panel still reduces over the whole
  matrix**, since a rollup measured on the capped rows would quietly become a
  rollup of "the 400 cells with the most evidence".

The general lesson, and it is why the surf was worth doing: **every one of these
pages had passing tests.** A test proves the code does what you wrote; it says
nothing about whether the page reads correctly, whether its sentences are still
true, or whether anyone can get through it. Read the rendered output
periodically — the defects it finds are not the ones CI is shaped to catch.

## The 2026-08-07 panel surf — the second pass, and what a derived check found

A read-only guest session ran the same exercise a day later: fetch all 26 pages
plus their exports and look at what they *rendered*. Nine defects, and the shape
is the one this file keeps naming — **a seam**. None crashed, none left an empty
screen, every one had passing tests.

The two that changed a number the owner reads:

- **The Strategy Lab threw away the matrix's denominator.** Each edge cell is a
  `deque(maxlen=50)` engine-side, so `n = 50` may stand for fifty outcomes or
  five thousand — and **1,731 of 3,531 verdict-carrying cells sat at that cap**.
  The engine has counted and persisted the evictions since 2026-08-04 under
  `__evicted__`, in a docstring quoting *this file's* rule about bounded buffers.
  `reduce_edge_matrix` dropped the key on its own `"|" not in str(key)` guard:
  **a field one repo writes and no repo reads**, #817 with the arrow reversed and
  the same shape as the price-action lane card the day before. Cells now carry
  `evicted` / `seen` / `sampled`, tri-state — `None` means *the engine did not
  say*, never *nothing was evicted*, because a bool there reads as a clean
  population in the flattering direction. Read alongside it: only **156 of 3,531**
  verdict cells contain a single delivered row, and 360 read a 100% win rate.
- **Layer G understated its own headline by 4.3×.** `wasted_pct` divided
  `unroutable` by *every* promotion while the numerator is only knowable for a
  row the engine stamped — so the panel built to expose #806/#807 read **19%**
  (10 of 52) where the measured share was **83%** (10 of 12). The right
  denominator was being computed one line below, under a comment calling it
  "honest", and never used. **Mirror the engine's denominators** includes the
  ones you compute yourself.

Three captions that named a cause the page could not observe — the 2026-08-06
class, recurring three times in one day:

- **`/invalidations`, and the fix for it was wrong in the opposite direction —
  which is the more useful lesson.** The page called an empty ledger *"the quiet
  case, not a fault"* while `invalidation_records.json` sat at **2 bytes, 22 days
  unwritten** over a book of 1,043 closed signals. The fix graded it on the
  artifact's **mtime** and badged it `WRITER STALE`: *"`invalidation_audit` has
  stopped recording, and every kill classification since that write is lost."*

  **The owner corrected it within the hour: invalidation and pre-TP are PER-USER
  settings, not engine-wide** (OWNER_BRIEF B17, `user_invalidation_settings`).
  With no user opted in, no kill fires, no row is written, and a 22-day-old empty
  file is exactly correct. That is the `/alerts` trap from 2026-08-06 arriving
  with **the sign flipped** — and the alarming version is the worse one, because
  a benign wrong caption makes a reader ignore a page while an alarming wrong
  caption sends the owner to debug a subsystem that is working.

  Two things to take from it beyond the fix:

  - **"Corroborating evidence" that shares a source is one fact read twice.**
    The WRITER STALE copy cited `/raw-edge`'s 0% invalidation share as an
    independent second signal. It is not independent: that bucket is derived
    from the same terminal `outcome_label`, so both numbers restate *no signal
    ever reached INVALIDATED* — which is precisely what the per-user
    explanation predicts. Before calling two figures corroboration, check
    whether they are computed from the same field.
  - **Grade on whether the artifact was OWED anything, not on its clock.** Ops
    cannot read per-user preferences, so it must not claim the feature is off —
    but it *can* see the population that would be harmed (#815): the
    closed-signal record stamps `INVALIDATED` on exactly the signals that write
    here. Zero of those → empty is right at **any** age. One or more with an
    empty ledger → a writer fault at **any** age. Unreadable → `owed_unknown`,
    graded as neither. The mtime is now context on screen, never the verdict.
    Note the expiry path (`main.py` `cleanup_expired`) also writes here but only
    as a race fallback, so 291 EXPIRED closes imply nothing is owed and are
    deliberately not counted.

  The same fix turned up a **second** bug in that function: the `missing` branch
  matched neither of its own producer's words (`_load` says `"missing: <path>"`),
  so a file the engine had never written rendered under UNREADABLE, *"a fault on
  our side"* — the wrong state and the wrong next move.
- **`/dark-signals` hardcoded a root cause for every future Binance ban.** The
  banner is correctly conditional on `ban_seconds`, and then asserted *"Root
  cause is engine-side (a dead key hammering listenKey)"* as fixed copy from the
  2026-07-24 diagnosis, while nothing on the page observes a cause at all. The
  breaker now records what Binance actually said and the page quotes it; where
  it knows nothing it claims nothing, and it says plainly that the ban is on the
  *box*, which any process sharing the IP can have earned.
- **`/sar-exit`'s empty-ledger sentence printed beside 800 stamped rows.** The
  2026-08-06 fix gave `unavailable` its own caption and left `dark`, `measuring`
  and `live` sharing one `{% else %}` — the caption following *one* state is not
  the caption following the state. The same panel was badged **LIVE — "pairs are
  stamping and resolving"** on a `classified > 0` test while **0 pairs** had ever
  completed out of 5,522 stamps, every rollup row reading `n live = 0` / `ΔR = —`.
  `one_armed` is now its own state and publishes the per-arm resolution split,
  because "324 resolved" and "324 resolved, all of them one arm" support
  opposite readings of the same page.

And three that were simply unreadable or unreachable:

- **`/truth` rendered no timestamp at all**, while serving a TTL-cached snapshot
  of `monitor-logs`. Its `cohort_edge_gate` row read `streak 85` beside a live
  pulse reading `streak 156` for the same probe, with nothing on either surface
  saying they were on different clocks. Graded now on the **engine's**
  `generated_at` — a surface may not grade its own freshness on a clock it
  supplies — with the lookback window named, since a figure here can disagree
  with a live panel for two independent reasons.
- **The guest tier was shown controls it could only 403 on.** The nav has been
  filtered from `GUEST_READ_ROUTES` since the tier shipped; **in-page controls
  were not**, and the filtering stopped exactly one layer short of what matters.
  `/exit-backtest` rendered a POST run form and the `run-now` job trigger to a
  read-only session, with the copy *"Button not responding? Use the plain link"*
  between them, coaching the reader into the refusal. The gate held, so this was
  never a security defect — it is the nav's own rule unapplied one level down,
  and **a control that 403s is indistinguishable from a broken page.**
  `guest_scope.may_use` reads the same table the gate enforces; there is no
  second list.

  **The derived check is what earned its keep.** Rather than hiding the two
  controls that had been noticed, `tests/test_guest_access.py` renders **every**
  guest-readable page, collects every form action, `hx-post` and `href` in it,
  and drives each one — and it immediately found two more nobody had seen: a
  destructive `POST /signals/sar/clear` ledger-wipe card rendered in full to a
  guest (confirm checkbox and danger button included), and a `/control` link on
  `/signals/entry-features`. Writing a list of controls to hide would have been
  silent on both, and on the next one.
- **Raw float repr on three pages** — a PnL column at `-0.47041707080504297`, a
  feed age at `54.348713397979736` seconds, TP levels at twelve decimals on an
  instrument quoted to seven, swept levels at `0.044309999999999995`. None is
  *wrong*, which is why they survived; the noise is the tell, since that last
  value is a level nobody computed. `app/template_filters.py` splits it in two,
  because prices and percentages are different problems: `price` keeps the
  instrument's own precision (this book spans `64328.80` and `0.02062` in one
  table, and `%g` would flip to scientific notation exactly on the sub-cent
  movers that dominate the feed), `pct` is fixed. Both render `—` for missing,
  never `0.00`.

**`test_templates_compile.py` was itself a hand-built mirror**, and its docstring
was the tell: *"mirrors the default `Jinja2Templates` environment the app builds
in `app/main.py` … so a template that compiles here compiles in the app"*. That
parenthesis stopped being true the moment `main.py` registered its first global,
and a mirror can only ever diverge toward **passing over a template the app
cannot render**. It imports the real environment now, and a second test pins the
wiring so a future refactor cannot quietly rebuild a local one.

**One finding was investigated and deliberately not fixed.** `/profit` rendered
in 27.6s during the surf — 20× every other page. Re-measured: **5.5s cold, 1.2s
warm, 0.55s on a narrower window**; the outlier coincided with the live Binance
ban, ~500 rows replaying at `FREE_RUN_CONCURRENCY=5` against 10s timeouts before
the circuit tripped. The path is already bounded — semaphore, per-signal cache,
terminal results cached permanently, degraded rows on a short TTL, and the
breaker short-circuits without a network call. Any change here would mean
choosing a half-open-probe threshold with no evidence. **A finding and a fix are
separate deliverables**, and "the number looked bad once" is not evidence about
what happens when you change it.

## A safety switch that cannot be thrown is the one state this page must shout (2026-09-02)

> **Fixed the same day, and the first attempt was the reason it needed fixing
> twice.** `#198` shipped this section and **nothing else** — 33 lines of
> CLAUDE.md, zero lines of code — so the owner's next screenshot was identical
> and he reported it still unresolved. **Writing the defect down is not fixing
> it, and a doc-only PR about a LIVE fault reads like a fix in the log**: the
> next reader finds it already documented and assumes it was handled. A
> doc-only PR about a live fault names the PR carrying the code, in its own
> body — and a session that ends with the fault still live says so at the top
> of `ACTIVE_CONTEXT.md`, in the present tense.
>
> What ships now: the engine publishes `availability` (`ok` /
> `not_configured` / `read_failed`), `detail`, `throwable` and `source`, and
> `/control` grades the **button** on `throwable` rather than the reading on
> `initialised`. Those are not the same question — with the api container
> blind the flip is routed to the engine over Redis, so the switch can be
> un-readable here and perfectly throwable, which the old boolean rendered as
> broken. Three states on the tile too: `Clear` in green over a switch that
> answered 503 was the flattering direction of the error, and the dangerous
> one.



`/control` rendered **"Kill switch unavailable — the engine reports it never
initialised (no Firestore / GCP creds in this deployment)"** and, beside it,
**"Global auto-trade — Unavailable"**. Both in `.muted` grey, as a note rather
than a fault. What that state actually means is that `POST /api/kill-switch`
returns **503**: the owner cannot halt auto-trade from the control plane at
all, against a B18 requirement that a kill-switch flip takes effect in under
five seconds. **The one control this repo exists to guarantee was inoperable,
and the page said so in the typeface it uses for footnotes.**

Three rules, each already in this file arriving at the safety section:

- **Grade an unavailable control as a FAULT, not as an absence.** A tunable
  that cannot be read is a blank; a switch that cannot be thrown is an
  outage. They must not share a visual class, and this one must lead the page
  above every tile.
- **The parenthetical is a cause the page cannot observe.**
  `_kill_switch_state()` returns `initialised: false` for *both* a process
  that never wired Firestore *and* a read that raised — and ops turns that one
  boolean into a confident sentence about the deployment's credentials. Same
  defect as `/invalidations`' WRITER STALE and `/dark-signals`' hardcoded ban
  cause: **name what the engine said, not why you think it said it**, and where
  the engine cannot distinguish two causes, ask it to publish which.
- **Which process holds the state, again.** In isolated mode the kill switch is
  initialised in the **api** container by `src/api/main.py`, which used a
  stricter precondition than the engine's own boot path — both
  `FIREBASE_PROJECT_ID` and `FIREBASE_SERVICE_ACCOUNT_PATH`, where
  `bootstrap.py` needs only the project and falls back to ADC. So this page
  read "unavailable" over an engine that was trading normally. The `INDEX COLD`
  and promotion-census `{}` defects were this same shape on diagnostic pages;
  here it was on the switch. The precondition is now identical in both places,
  pinned engine-side by a test comparing the two guard sets on the **AST** —
  and the flip falls back to the engine over Redis regardless, because a
  precondition that has diverged once can diverge again.


## `/system/firestore` — the read allowance, and the bill at 1,000 members (2026-09-02)

Firestore refused the project at 00:41 UTC on 53,000 document reads against a
50,000/day allowance, and **every Firestore-backed path failed together**: the
keystore (so every signal fanned out to zero users), the kill switch (so the
emergency stop 503'd — the stop and the thing it stops failing at once), the
tunables and the dispatch log.

**That budget is a hard ceiling, not a bill**, which is why this page sits in
System beside the container X-rays rather than under Diagnostics: past the
allowance a project whose billing account is not in good standing is *refused*.
Guest-readable for the same reason the rest of System is — it reads the engine's
census through the diagnostic catalog, which a guest can already reach, so it
widens nothing.

The owner's auto-trade target is **1,000 members**, and that number is the whole
point of the page. Every per-user read is invisible at one user and linear in
subscribers: `worker_manager`'s roster scan cost 1,440 reads a day on this
account and **1.44 million** at the target, and nothing in the GCP console, the
bill, or the engine's own census would have said so until the subscribers
arrived.

Rules it carries, each one this file's own arriving at a cost surface:

- **The projection is the ENGINE's, rendered here.** Ops ports the engine's
  arithmetic and does not invent it — a second implementation of a cost model is
  a mirror that drifts silently, and it drifts in the flattering direction.
- **Which sites scale is declared by the engine from what the CODE does**, not
  inferred from the numbers, and an unrecognised site is assumed to **scale**. A
  flat site wrongly scaled overstates a bill somebody then checks; a per-user
  site wrongly called flat is invisible until it is too late.
- **Both Firestore location tiers are published and neither is called "the"
  price.** The project's region is a console fact, not a code fact, and quoting
  one silently is choosing the half of a number the reader cannot check. Cost is
  charged on the **excess** only — the first 50,000 are free every day, and
  charging the whole figure overstates a small overage by the entire allowance.
- **A short uptime is badged, not quoted.** `per_day` extrapolates from the
  process's own uptime; ninety seconds of data produces a confident daily figure
  that means nothing.
- **Three states for the census, never pooled**: `unreachable` (a network
  question) · `not_reported` (an engine predating the entry — a deploy question)
  · `empty` (running, nothing recorded, which after a restart is correct and
  uninteresting). `ok: false` is checked **before** the generic error key,
  because an engine that answered and refused is not an unreachable one, and
  reading it as unreachable sends the operator to check a network that is fine.
- **The invalidation channel is graded on its own counters.** The three control
  documents are no longer re-read on a TTL — a write bumps a Redis generation and
  readers drop their caches on the next tick — so a *dead* channel is invisible
  in the ordinary case, because the 300-second defensive floor still converges,
  minutes late. `bumps` climbing with `polls` at zero is the only thing that can
  say a kill-switch flip is on the slow path.

## The verdict must not outlive the reading (2026-09-02, hours after the fix)

`/control` shipped the availability work and the owner's very next screenshot
read, on one card, in this order:

> ⚠ **STATE UNREADABLE — Firestore refused the read.**
> Not a safety pause and not "off": we could not ask. Engine said:
> `ResourceExhausted: 429 Quota exceeded.`
> ✓ **Disengaged — auto-trade allowed.**

The banner was correct and new. The green line under it was the **exact defect
the banner was added to remove**, still there, because the guard went on the
TILE and the card BODY stayed unconditional — `{% if ks.get('engaged') %}`
running whether or not `engaged` was a reading. *Fixed one writer, not the
field*, on the safety card, in the flattering direction.

Every test written that day asserted the tile (`badge-ok">Clear` absent) and
**not one asserted the card body**, so a full green suite sat over a page that
contradicted itself in adjacent lines.

Three rules:

- **An unreadable state renders NO verdict.** Not a softer verdict, not a
  greyed one — none. The card says *"No state is shown because none was read"*
  and stops. A blank with a cause is the honest artefact; this repo has said so
  about panels seven times and had not applied it to the control itself.
- **…and it offers BOTH controls.** We do not know which way the switch is set,
  so a lone "Engage" button asserts it is currently disengaged — **the verdict
  smuggled back in as a control.** The flip does not depend on the read, so
  both are reachable.
- **When you add a state, grep for every place the OLD states render.** The
  banner and the verdict are two renderers of one fact, in one file, forty
  lines apart. A new branch above an existing one does not disable it.

Corollary on the auto-trade card, because its wrong caption is worse than the
kill switch's: *"DISABLED — no new orders are placed"* is a claim about what
the **engine** is doing, and a failed read in the **api** process cannot
support it. The engine reads the same flag with its own client and may be
trading perfectly — which is the `INDEX COLD` shape once more, this time
telling the owner his book is halted when it is not.

## …and one day later the card it graded was deleted with its subsystem (2026-09-16)

Engine #1037 deleted the Telegram broadcast channels outright (owner: *"no
subscribers in telegram channels"*), so the engine no longer publishes
`telegram_channels_enabled` or `telegram_bypassed`. The card above therefore
degraded to its own `not_reported` branch — which reads *"This engine does not
publish `telegram_channels_enabled`. That is an engine predating this page, so
it is a deploy question."*

**That sentence would have been false and would have sent the owner to check a
deploy that was fine.** It is the `/invalidations` WRITER STALE defect and the
`/dark-signals` hardcoded ban cause a fourth time: **a caption naming a cause
the page cannot observe.** The engine does not predate the keys; the keys are
gone. A tri-state that correctly distinguishes *absent* from *False* still
cannot distinguish *absent because old* from *absent because deleted*, and only
one of those has a next move.

So the card, its reducer and its 270-line test file are removed rather than
re-captioned. A panel whose entire content is "this subsystem no longer exists"
is clutter that misleads the next reader more than its absence does.

**The two drop-reason sentences went with it, deliberately.**
`no_channel_configured` and `delivery_failed` were raised only inside the
deleted send block, so the engine cannot emit either. Keeping their copy would
hand a *resurrected* channel drop a friendly, expected-looking sentence;
without it the reason renders under its raw name badged `unclassified`, which
is exactly what it would be. That is the `MEASUREMENT_SUFFIXES` rule read in
the other direction — the table iterates the engine's payload, so removing copy
for a reason the engine cannot send makes its return visible instead of normal.

**What did NOT change: `app/agent/notifier.py`.** The monitoring agent's
Telegram pager is one of the two bots the owner kept, and it addresses a chat
rather than a channel. A cleanup that took the pager with it would be worse
than the clutter it removed, because a dead pager sends no message — and
`/alerts` has already paid for asserting a delivery path it did not have.

---

## A grade that is an equality between two counters is satisfied by nothing (2026-09-15)

`/signals/router-drops` gained a card for engine #1034, which took Telegram out
of the money path and switched the broadcast channels off. With channels off
every delivered signal takes the bypass branch, so `telegram_bypassed` must
track `delivered` one for one — and the card **grades** that rather than
printing it, which is the whole point of the panel.

The grade was `bypassed == delivered`. That is **trivially true at 0 == 0**, so
a freshly restarted engine rendered

> **Delivered** 0 · **Bypassed Telegram** 0 &nbsp;`tracks delivered`

in green: a confirmation drawn from a population that cannot support one. The
counters are per-boot and reset on every deploy, so it is the state the page is
in **precisely when it is most likely to be read** — right after the merge that
put it there.

Two things make this worth writing down rather than filing as a typo.

- **It contradicted its own change's reasoning.** The engine PR body said
  zero-vs-zero proves nothing, and the session report to the owner said it
  again, in the same hour, while the page said the opposite in the typeface it
  uses for good news. A caption can disagree with the argument that produced
  it, and nobody re-reads the argument.
- **No test could have found it.** The reducer did exactly what it was written
  to do and the arithmetic is correct; the defect is that it is the wrong
  question over an empty set. It took loading the page. That is the 2026-08-06
  panel surf's lesson arriving *ten minutes* after a ship instead of a week.

The fix is this file's own rule, which the card had applied to the flag
(`not_reported` / `on` / `off`) and not to its own check: **three states, never
two.** `no_traffic_yet` is its own amber badge with copy saying nothing is
confirmed and when to come back; `tracks_delivered` is `None` there rather than
`True`, exactly as an absent flag is kept apart from a `False` one.

And the channels-**ON** case is deliberately NOT given the same treatment: there
the branch is never taken, so a zero is the correct *final* answer rather than
"waiting for evidence", and grading it would print a fault over a healthy
engine. A test pins that the new state is channels-off only — otherwise the two
zeroes read alike again from the other direction.

**The general form, for the next panel: ask what a grade renders BEFORE any
data arrives, and whether that reads as a verdict.** An equality, a ratio with
a zero denominator guarded to 0, a "no failures seen" — each is satisfied by an
empty population, and each fails in the flattering direction.

## A blank error is still an error (2026-09-03)

`/signals/ai-governor` rendered, on its first real load:

> **NOT REPORTED** — the engine has no `read.ai_governor` catalog entry. That
> is an engine predating this page, so it is a deploy question.

The engine had the entry, was answering it, and **listed it in the diagnostic
console one tab away**. A reload showed the full panel. The page had sent its
reader to check a deploy that was fine, and then told him nothing was wrong.

**The mechanism is one falsy string, and it is not where anyone would look.**
Two producers put a payload in front of `classify`, and they share a key:

* the ENGINE's catalog envelope (`360-v2/src/diag_catalog.run`) always carries
  `ok`, and always carries `error` — **empty on success**;
* ops' own transport wrapper (`engine_api._get` / `_post`) carries `error` and
  `endpoint`, and no `ok` at all.

`str(httpx.ReadTimeout())` is `""`. So a timed-out call produced
`{"endpoint": …, "error": ""}`, which fails `if payload.get("error")` exactly as
a healthy call does — and the payload was then graded on its **shape**, where a
missing `measure_enabled` means "an engine that has never heard of this entry".
Read live through the console, that is verbatim what the run returned.

Three rules:

- **Tell producers apart by a key only one of them has, never by whether a
  shared key is truthy.** `ok` is the discriminator; `error` cannot be, because
  the engine sets it on success.
- **Fix the writer as well as every reader.** `_named_failure` makes an
  unmessaged exception name itself, so no page can inherit a blank cause again
  — "blank needs a cause before it gets a caption", one layer below the pages
  that render one. `/system/firestore` had the identical check and graded the
  same timeout as `empty`: *"running, nothing recorded"*, the benign caption for
  an outage, on the page read during a quota incident.
- **An intermittent wrong caption is worse than a permanent one.** A reload
  showing data teaches the reader that the first screen was noise.

**And the counts on that page needed the vendor's own words.** `bad_json` 9 ·
`timeout` 5 · `empty` 3 · `http_error` 3 — 20 calls, 20 failures, 0 verdicts —
and `bad_json` alone covers a truncation, a wrong-typed answer and an error
envelope. The engine now publishes a bounded ring of what the provider actually
said plus `finish_reason` and a thinking-token column; this page renders it
beside the unbounded counts. `place_failed` on `/signals/trail-governor`, one
lane over.

**A payload key must not collide with a dict method — for the second time.**
The throttle table's "What it means" column rendered
`<built-in method copy of dict object at 0x7…>` at the reader, because Jinja
resolves `row.copy` to `dict.copy` before the item named `copy`; the refusal
table was one refusal away from the same. `/system/redis` paid for this on
`keys` and the fix there was a rename, so the lesson existed and did not
generalise. The guard is now derived —
`set(row) & set(dir({}))` must be empty for every annotated row — rather than a
list of forbidden names.

**One retraction, recorded because the method matters more than the finding.**
This session first reported that the diag console renders Run buttons to a
read-only guest and 403s every POST. It does not. `curl -L` re-issued the POST
against the redirect target (`/diagnostics/console`), which is correctly
refused, and the refusal page names *that* path — which was on screen and went
unread. The console works for a guest exactly as `GUEST_ACTION_ROUTES`
documents. **Check the tool before blaming the system, and read the whole
refusal.**

## `/signals/market-brain` and `/mcp` — the hidden AI test (2026-12-24)

The hourly AI analyst and its pages (`/analyst`, `/signals/analyst`) were removed on
2026-12-24. The same day the owner approved a different hidden test, run the same way
(scheduled Claude sessions on the owner's plan, no paid API), so `/mcp` and the machine
tokens are back with a new, shorter tool table. `docs/MARKET_BRAIN.md` has the setup.

- **The tool table in `app/routes/mcp.py` is the whole scope.** One tool writes, and what
  it writes is read by nothing on the money path (asserted engine-side).
- **Ops computes none of the scores.** The page renders `read.brain_report`, and its test
  drives the engine's real `submit` and `report`.
- **A rejected review is an answer, not an error** (`isError: false`): the AI has to read
  the reasons to correct itself. Only a failed call is an error.
- "All marks met" arms nothing. Using an action live is a separate owner decision.

## The 2026-11-25 refinement — three things the live reads taught (#241–#247)

An outside audit was applied as five phases, each checked against production
in a guest session. Three defects were invisible to every test and to the
local render, and each has a derived guard now:

- **Cloudflare caches `/static/*` for four hours, and nothing was versioned.**
  Every deploy served new HTML over the previous stylesheet, so Phase 2 went
  live unstyled. Link assets with `static_url('style.css')`, which appends a
  hash of the file's bytes; `tests/test_static_cache_busting.py` fails on any
  bare `/static/` link. **A page that renders right locally can be wrong in
  production for reasons the repo cannot see — read the live page after a
  deploy, not just the test run.**
- **Jinja's `Undefined` is not `None`, and `x.k is not none` is TRUE for it.**
  `/signals/analyst` 500'd whenever one row carried `market: {}`, because the
  template read `m.net_pct` and handed `Undefined` to `pct`. Read optional
  payload keys with `.get`; the number filters now render `—` for
  `Undefined` too, so a display filter can never take a page down. The test
  fixture always had a full block — a fixture chooses a shape and then agrees
  with you about it, again.
- **The nav lives in `app/templates/_nav.html`.** `base.html` imports it and
  `/_partial/jump-index` (the Ctrl+K palette) reads it, filtered by the same
  set the gate enforces. Tests that check the nav parse that file. Two traps
  found moving it: a Jinja comment is not allowed inside a `{% set %}`
  expression (every page failed), and inlining the route list into each page
  would have changed the meaning of every "this URL is absent" assertion —
  the palette fetches it on first open instead.

## Data sources (one-line each)

| Source | Module |
|---|---|
| Live engine REST API (`/api/pulse`, `/api/signals`, …) | `app/data_sources/engine_api.py` |
| Engine `data/*.json` mounted at `/engine-data` (read-only) | `app/data_sources/data_volume.py` |
| `monitor-logs` branch artifacts (TTL cached) | `app/data_sources/monitor_logs.py` |
| `docker exec engine python /app/scripts/diag_*` | `app/data_sources/diag_runner.py` |
| Monitoring agent's active-alert Redis state | `app/data_sources/agent_alerts.py` |
| Binance Futures public 1m klines (no key, read-only) | `app/data_sources/binance_klines.py` |
| Closed-signal record — `signal_performance.json` (`/track-record`, `/performance`) | `app/data_sources/data_volume.py` |
| Trailing-exit + governor arms, five lanes — `sar_live_arms_v1` · `dark_sar_arms_v1` · `atr_trail_arms_v1` · `dark_atr_trail_arms_v1` · `ai_gov_arms_v1` (`/signals/sar-live`, `/signals/atr-live`, `/signals/governor-live`) | `app/data_sources/data_volume.py` (`trail_arms`) |
| Dark emission lane — `dark_signals_live_v1.json` (`/signals/dark-live`) | `app/data_sources/data_volume.py` |
| Live marks for open rows (whole futures book, one request, TTL-cached) | `binance_klines.BinanceKlinesClient.fetch_all_prices` |
| Live-arm freshness test fixture — real engine output, regenerate with 360-v2 `scripts/gen_ops_sar_live_fixture.py` | `tests/fixtures_sar_live_freshness.json` |
| "Held to stop" free-run replay (Profit tab) | `app/data_sources/free_run.py` |
| Scaled-exit what-if simulator (Profit tab) | `app/data_sources/exit_sim.py` |
| Exit-method what-ifs on the dark feed — reads the engine's held-to-stop arm, prices `exit_sim`'s catalog | `app/data_sources/dark_exit_sim.py` |
| Structural SL/TP1 snap stamps — `structural_snap_v1.json` (`/signals/structural-snap`) | `app/data_sources/structural_snap.py` |
| Engine diagnostic catalog — `GET /internal/diag/catalog`, `POST /internal/diag/catalog/run` (`/diagnostics/console`) | `app/data_sources/engine_api.py` (`diag_catalog` / `diag_run`) |
| Engine CPU-against-quota + running config — `/internal/diag/host-resources` (`/system`) | `app/data_sources/engine_api.py` (`host_resources`) |
| Firestore read census + cost-at-N-members projection + invalidation-channel counters — via the diag catalog (`/system/firestore`) | `app/routes/firestore_cost.py` |
| CoinDCX venue status (`coindcx_status.json`, rewritten every reconcile cycle, carries its own cadence) + the owner's real-account self-test report (`coindcx_self_test.json`) — `/control/coindcx`; fixture is the engine's own output (`tests/fixtures_coindcx.json`) | `app/data_sources/coindcx.py` |

## Conventions

- All runtime config via `app/config.py` env-overridable settings.
- FastAPI async everywhere — no blocking HTTP in routes.
- HTMX partials are routes prefixed `/_partial/...` returning HTML fragments.
- Templates extend `base.html`; `login.html` is the one exception (standalone).
- Owner-only auth — password gate via `OPS_AUTH_TOKEN` + optional TOTP second factor via `OPS_TOTP_SECRET` (enroll with `python scripts/generate_totp_secret.py`; audit F-08).
- Numbers reach templates as raw floats; render them through `app/template_filters.py`
  (`price` / `pct` / `secs`), never as a bare `{{ value }}`. `price` keeps the
  instrument's own precision because this book spans `64328.80` and `0.02062` in one
  table; `pct` is fixed-place because a percentage has no tick size. Both render `—`
  for missing — an em-dash is "the engine did not report this", and `0.00` there is
  how a blank becomes a finding. Timestamps go through `when`
  (`2026-09-24 11:50 UTC`), never a slice of an ISO string.
- Every class a template uses must be defined in `app/static/style.css`
  (`tests/test_css_classes.py` derives the set). An undefined class renders as a
  browser default and fails nothing else — that is how Promotions looked "raw".
- In-page controls are filtered for a read-only guest with `may_use(request, path,
  method)`, off the same `guest_scope` table the gate enforces — never a second list.
  `tests/test_guest_access.py` derives the requirement by rendering every
  guest-readable page and driving every form action, `hx-post` and link in it.
- Templates render unknown payload shapes via `tojson(indent=2)` rather than crashing on shape drift — the engine REST surface is the source of truth, this dashboard adapts to it. (The mobile app's screens follow the same rule: pull fields defensively, fall back to a raw-JSON card.)
- The `/api/v1` JSON surface (for the native app) authenticates with **ops-issued app-tokens** (`app/app_tokens.py`, stored hashed; `revoke-all` is the lost-phone switch). The engine's owner-tier Bearer must **never** ship inside the APK.
- Push alerts go through `app/fcm.py` (FCM HTTP v1 via `httpx` + `google-auth` — deliberately no `firebase-admin`) to tokens in `app/device_registry.py` (plain-file registry shared across the web and agent containers; read fresh, mutate under a lock). The whole push path is disabled-safe: no `FIREBASE_SERVICE_ACCOUNT`, no-op.
- Agent detectors are pure functions — all inputs arrive as parameters, no hidden I/O — so their tests pass plain dicts without live network or Docker.

## Hard limits

- No engine code is modified from this repo. (Engine *endpoints* are added in `mkmk749278/360-v2`; ops only *calls* them.)
- **Writes to engine state are allowed only through owner-gated engine endpoints, and only when audited** (see Control doctrine above). No direct mutation of engine data files, Redis, or SQLite from this repo — control flows through the engine's HTTP control surface, which owns the invariants (kill-switch write-through, FSM transitions, blast-radius caps). Never reach around the engine to flip state.
- No multi-user. No multi-tenant. No publicly-accessible endpoints (everything behind the auth gate). As a control plane this matters more, not less.
- The `docker.sock` mount is acceptable only because access is owner-only; never broaden user access without first replacing the diag runner with an engine-side endpoint.

## Commands

```bash
# Local dev
OPS_SESSION_SECRET=dev OPS_AUTH_TOKEN=dev uvicorn app.main:app --reload

# Tests
pytest -q

# Docker build + run (web app + monitoring-agent + redis)
docker compose up --build

# Monitoring agent locally
python -m app.agent.runner

# Native ops app (mobile/)
cd mobile && flutter pub get && flutter test
flutter run                                                  # against ops.luminapp.org
flutter run --dart-define=OPS_BASE_URL=http://10.0.2.2:8000  # against local ops
```

## `/signals/sar-live` — the second arm (2026-08-09)

Two panels added for the owner's questions: *"add max profit hit before hitting
SL like live feed"* and *"add strategies to check what if you move SL after
moving 3% etc"* (engine `sar_live_shadow._step_hold`, `src/sar_exit_strategies.py`).

**The MFE column on this page is not "max profit", and never was.** The engine's
SAR loop stops advancing `mfe_pct` at the arm's own exit, so on a row that
flipped out early it records how far the trade ran *before SAR closed it* — a
figure that is always about right and never means what a reader assumes. This is
#869's defect arriving on a second page: the shape is fine, the definition is
not, and it is worse than a blank because a blank prompts a question. The engine
now walks a second arm to the **original** stop; the two peaks render in separate
columns and are never blended.

Rules the panels carry:

- **The horizon bucket is a FLOOR, not an answer**, and is never pooled with the
  rows that reached their stop. Pooled, a growing horizon bucket moves the
  headline without one trade behaving differently.
- **Read "Armed" before any PnL column.** A rule whose trigger the trade never
  reached is an ordinary trade on the original stop and scores exactly the
  baseline — so a rule armed on 5% of the book has not been tested whatever its
  average says. A test pins the never-armed-equals-baseline property.
- **The edge column is PAIRED** — measured only on rows where the rule and the
  baseline both priced, never two populations differenced. And the fee is
  charged to the baseline too, or the cost of trading becomes an edge.
- **The engine's `open` set stopped meaning "running SAR arms".** It now holds
  rows whose SAR arm exited hours ago while the held arm walks on, so
  `reduce_arms` splits on the row's own `status`, not on which list the engine
  filed it under. Reading `open` as live would put a resolved fill in the Running
  table under a live mark and a "Dist. to stop" column — a finished trade
  rendered as an open one, on the page whose whole identity is that difference.
- **`pre_arm` rows are their own bucket.** A row written before the arm shipped
  carries no `hold_status`; it is owed nothing and ages out on its own, and
  counting it as unresolved reports a fault that is not happening.
- **Coverage is graded, not merely counted** — on `pnl_level_pct`, which every
  row carries whichever bucket it lands in (the 2026-08-07 dark-feed rule).

**The label seam, caught by rendering rather than by a test.** The per-arm state
carries a rule *key*, not a label, so the first cut rendered `be_3` / `lock1_3` /
`trail2_3` at the reader: right numbers, unreadable headings, sixteen passing
tests. The catalog now ships **in the ledger** (`strategy_catalog`, written once
per file) and ops looks each key up — one writer, one reader, and a rule the
manifest does not describe renders badged rather than renamed. `MEASUREMENT_SUFFIXES`
wearing a sixth hat. **Render the page once before calling a panel done.**

And the cross-repo tests **drive the real engine module** (`_engine_rows()` steps
actual arms through `sar_live_shadow`) rather than a fixture, because a fixture
chooses a shape and then agrees with you about it — `zone_distance_atr` and the
price-action lane card both cost a session to that.

## `/signals/atr-live` and the lane selector — four populations, never pooled

Added 2026-08-09 (engine `src/trail_mechanisms.py`, `src/atr_trail_live.py`) for
the owner: *"exactly implement same for ATR-trail (Chandelier), and also
implement ATR-trail (Chandelier) and SAR on the dark feed too, then we can see
which actually makes a good setup, then we decide the exit mechanism. Live feed
is mostly MVRTP only; in the dark feed we at least have some other paths."*

**"Exactly the same" is an argument for one handler and one template.** The
engine runs one arm engine with a mechanism parameter, so `/signals/sar-live`
and `/signals/atr-live` are the same page with a different level function behind
it. Two route modules would be two places for the next panel to be added to,
which is how one surface silently stops showing what the other does — and both
pages carry six sessions' worth of hard-won columns that must not fork.

Both pages take `?lane=delivered|dark`, so there are **four populations and four
files**, and the split is not cosmetic:

| | Parabolic SAR | ATR-trail (Chandelier) |
|---|---|---|
| Delivered signals | `sar_live_arms_v1.json` | `atr_trail_arms_v1.json` |
| Dark feed | `dark_sar_arms_v1.json` | `dark_atr_trail_arms_v1.json` |

Rules the pages carry:

- **The delivered lane is the only evidence allowed to justify changing what
  subscribers receive**, and the page badges which one you are on before any
  number. A dark row reached nobody; pooling would inflate that evidence
  silently, because a reader who has not heard of the second population cannot
  filter it out. `TRAIL_ARM_FILES` is the single lookup — a page never assembles
  a filename of its own, and an unknown mechanism reads **nothing** rather than
  falling back to SAR's file under its own heading.
- **The dark lanes are on a different clock.** They ride the maintenance loop's
  ~5-minute resolve cycle, not the monitor loop's 60s heartbeat, so
  `LANE_STALE_SEC` is per lane. One bound for both would print FROZEN over a
  perfectly healthy dark lane — the caption naming a cause the page cannot
  observe, which this repo has paid for three times.
- **The mechanism block comes out of the LEDGER.** Label, parameters and whether
  the mechanism carries a direction are written by the engine into every file
  (`reduce_mechanism`), exactly as `strategy_catalog` and `spec` are.
  `MECHANISM_FALLBACK` exists only so a pre-manifest ledger renders, and the page
  **badges FALLBACK LABELS on screen** when it is used — a silent fallback is a
  mirror nobody knows is a mirror, which is how `MEASUREMENT_SUFFIXES` drifted
  for a week. A mechanism ops has never heard of keeps the engine's own label
  rather than borrowing another's short name.
- **A chandelier has no direction of its own**, so `sar_up` is `None` on those
  rows and renders as an em-dash. Not `False`: "does not answer that" and "says
  down" are different facts.
- **Read the risk columns before the PnL on the ATR page.** Unlike SAR — whose
  direction genuinely opposes the trade about a fifth of the time — the trail is
  nearly always onside at entry, so it cancels the evaluator's stop from bar one
  and replaces it with one that is frequently **wider**. That is what
  `r_level_risk` is for, and it is why a chandelier verdict must never be read in
  R alone. PnL % still leads.
- **The export stamps `mechanism` and `lane` on every row.** A spreadsheet is
  exactly where two populations get averaged into one, and a download that cannot
  say which mechanism or which delivery it describes is the artifact the whole
  file split exists to prevent.
- **The label is one string across surfaces.** `dark_signals.METHOD_LABELS["atr"]`
  and the ATR page's label are asserted equal, and
  `tests/test_atr_trail_contract.py` drives ops' **real** bake-off simulator and
  asserts it fills at the engine's chandelier level (agreement to 1e-9 on a
  shared vector). Two surfaces under one label computing two different levels
  already cost a session on 2026-07-31, and the agreement on the easy majority is
  what made it invisible.

## Copying a one-shot secret is part of the hand-off, not a nicety

`/control/access` displays a minted read-only code **exactly once** — only its
SHA-256 hash is stored, so a partial hand-selection costs a whole grant. The card
now carries copy buttons for the code, the `/guest` URL, and both together.

Two things it does deliberately:

- **The button copies the value the SERVER rendered**, and the test asserts the
  button's payload against that value rather than against the button existing. A
  copy control wired to the wrong string is the failure being guarded.
- **`navigator.clipboard` is undefined over plain HTTP and in some embedded
  browsers**, so the failure path *selects* the text and says so. A button that
  appears to work and does nothing is worse than no button when the thing it
  copies cannot be shown again — the same class as a control that 403s being
  indistinguishable from a broken page.

The URL is derived from the request rather than hardcoded, because the page is
reachable on the deployed host and on a local dev server and a copy button that
hands over the wrong host is worse than none.

## A control must show the state it is about to change (2026-08-10)

The owner set his own account's exit mechanism to SAR from `/control/users`, got
the flash confirming it, and the card still read **default (SL/TP FSM —
unchanged)** on every reload. Nothing was broken: the write landed (the trail
governor page showed both his open positions carrying `mechanism: sar`), and the
select was simply three hardcoded `<option>`s with no `selected` — over a lookup
payload that had never carried the field. A write with no read-back, on the one
control in this repo that changes how a real position closes.

Rules, and the first is the control doctrine's own sentence arriving at a `<select>`:

- **The engine is the source of truth, so read it back and render it** — the
  engine's lookup now returns `exit_mechanism` + `governor_enabled`, and the card
  states the live state *above* the control rather than only inside it.
- **Three states, never two.** `LIVE` (mechanism set **and** master switch on) ·
  `SET, NOT RUNNING` (set, switch off — a real state, and the one where a page
  showing only the per-user half would call an inert setting live) · *not
  reported* (an engine that predates the field). The last is not `default`, and
  merging them is "blank needs a cause before it gets a caption" at a control.
- **Use `.get`, not attribute access, for a field an older engine may not send.**
  Jinja yields `Undefined` for a missing key, which is neither `none` nor a
  value — the first cut fell past both branches and printed the "set" wording
  with a blank mechanism name.
- **Assert the tag, not the word.** The pre-fix page contained `sar` too, in an
  option nobody had chosen; the guard checks `selected` inside the option tag and
  fails against the old template.

## `/signals/trail-governor` — `place_failed` needed the exchange's words

Same session. Once the governing timeframe was corrected the governor reached the
placement step and Binance refused **every** stop: `place_failed` climbing 2 per
sweep with `handovers` stuck at 0. The page could show the integer and nothing
else — and -2021 (the level is already through the mark), -1111 (rounding),
-4015 (duplicate id) and a disconnected key are that same integer with four
different next moves.

The copy made it worse rather than merely incomplete: it called `place_failed`
*"the safe failure: nothing was given up"*, which is true about protection and
silent about a mechanism that will never hand over. **A caption that is true
about the wrong axis reads as reassurance.** The engine now publishes the last
few rejections; the page renders them, says `—` where the rejection did not come
from Binance at all, and prints the ring's size against the unbounded count so
the newest few cannot read as the whole population.

## Two resting stops, and why the copy about them had to change (2026-08-10)

`/signals/trail-governor`'s `orphan_cancel` paragraph explained why two stops
resting at once is safe: *"Both are `closePosition`, so the nearer level wins and
the position cannot double-close."* That sentence was the engine's own design
argument, ported faithfully — and the design it described could never run.
Binance refuses a second `closePosition` stop in the same direction (-4130), so
the governor's stop is now `reduceOnly` for the position's own size. One of the
two resting orders is no longer a `closePosition`, and the safety argument is a
different one: whichever level triggers first closes the position, and the
exchange cancels the reduce-only remainder rather than opening or flipping
anything.

The rule this is an instance of: **when the engine changes the shape of a thing,
ops' explanation of why it is safe is part of the change.** A paragraph that
still describes the old shape is wrong on screen even though every counter above
it is right — and it is the kind of wrong a reader cannot detect, because it
reads as authoritative and internally consistent. A route test now asserts the
page does not say "both are closePosition".

## `/control/promotions` — the dark feed's control panel (2026-08-12)

Added with engine #923 for the owner: *"add new tab that actually we can promote
from dark to live with conditions, each path has master control promote switch
and then options to add regimes, gates, sessions etc … and in dark measuring
continuous as usual."*

Per path: a master switch plus the gates, regimes, sessions, direction and
confidence floor under which that path's diverted rows stop being diverted. Its
own sub-tab for the reason `/control/access` has one, with its own flash key.

**The evidence renders beside the checkbox that selects it**, and that is the
page's whole design constraint. A control one click away from a number the owner
has to open another page to read is a machine for promoting the top row of a
table. So each dimension's cells print **n, campaigns, then the average**, in
that order, **sorted by evidence and never by edge**, with the cell count on
screen — `FAILED_AUCTION_RECLAIM` is the standing example of what reading a thin
cell costs, and here it would have been one click from live.

Rules the two surfaces carry:

- **Five rule states, not two.** `none` · `off` (conditions kept — re-arming is
  one switch) · **`inert`** (armed with an empty allow-list: not off,
  *unfinished*, and the state an operator is most likely to misread as working)
  · `master_off` · `lane_off` (the dark lane is off, so the rows the rule would
  promote are killed upstream and never reach it). Both master switches render
  together, because a rule is inert if either is off *for different reasons* and
  a page showing one cannot say which half is missing. The exit-mechanism
  control's "three states, never two", with the switches this chain actually
  has.
- **Four populations, never pooled.** `delivered` · `promoted` (incl.
  router-dropped) · still `dark` · **`unstamped`**. `promoted_enqueued` is never
  rounded up to delivered — the correlation lock alone takes ~89% of what the
  router dequeues, so "promoted 20" and "20 subscribers saw it" differ by an
  order of magnitude. And a row written before the mechanism is `unstamped`
  rather than "not promoted": those rows are the **entire evidence base for the
  first rule**, and folding them into the population the rules *declined* looks
  right on the day it ships and diverges silently after.
- **One reducer for both pages.** `app/data_sources/dark_promotion.py` serves the
  control page and the dark feed, so a condition cannot be worth one thing where
  it is chosen and another where it is judged.
- **Arming needs a confirm; disabling does not.** A confirm on the safe direction
  only teaches the operator to click through both.

**Two defects found by rendering the page, not by testing it** — the 2026-08-06
lesson arriving during implementation for the second time:

- **`is_promoted` iterated ops' own list of three known delivery states**, so a
  fourth state in the ledger vanished from `n_promoted` entirely: the figure
  that says how many rows a rule put on the queue, silently under-reporting
  itself. `MEASUREMENT_SUFFIXES` wearing a **fourth** hat, and the fix is the
  usual one — match the engine's `promoted_` prefix, count what cannot be
  classified under its own name, and keep an unknown state out of both
  `delivered` and `dropped` so it can neither improve nor worsen the delivery
  rate.
- **`tests/test_guest_access.py` caught both new panels linking to
  `/control/promotions`**, which a read-only guest can only 403 on. The derived
  check earning its keep a second time: nobody had noticed, and a hand-written
  list of controls to hide would have been silent on both.

**The form posts plain repeated checkbox fields and is read as such.** The first
cut joined them into a hidden input with JavaScript on submit — with JS off that
posts *no allow-lists at all*, and because an empty allow-list is fail-closed
engine-side, the owner would get a rule saved, armed, and promoting nothing. A
control that appears to work and does nothing, this time wearing the shape of a
working promotion.

### Marginal evidence, conjunctive rule — the defect the page's own design had (2026-08-17)

Owner: *"still no LSR or any dark feed signal that we enable is actually
delivered to users, not came to live feed."* Two walls, and the page showed
neither.

**Every evidence table on this page is MARGINAL and the rule built from them is
an INTERSECTION.** One table per gate, per regime, per session, each sorted by
evidence with its cell count printed — every honesty rule this repo has, applied
one dimension at a time. And a reader ticking the best-looking cell of each can
save a rule whose conjunction matches **nothing**, with all of those numbers
still reading well-evidenced. That is not a rendering bug; it is what a control
built out of marginal tables does, and the fix is to publish the **joint** count
beside them: *"over this path's N closed dark rows, the rule as saved selects
M."* Zero is a legitimate answer and now says so on screen.

Beside it, the engine's own refusal census (engine-side: `dark_promotion`
counted `unmet:{setup_class}`, one integer over five dimensions, and threw the
dimension list away). Rules the two panels carry:

- **`by_dimension` and `sole_blocker` are different questions and both render.**
  The first sums past the candidate count by design — a conjunction can fail on
  three conditions at once — and the panel says so, or a reader adding the column
  and overshooting reads it as a bug. The second is the actionable one: *relax
  this and exactly this many rows promote.*
- **Three states for the census, and the middle one is the point.**
  `not_reported` (an engine predating it, **or** an API container that never got
  the engine's published block) · `idle` (reporting, nothing refused — the rule
  is not what is stopping the path, look upstream) · `refusing`. Collapsing
  `not_reported` to zero makes "refused everything" and "never evaluated"
  identical, which is the defect being repaired.
- **Ops' replay is labelled as a replay.** `rule_unmet` is a second
  implementation of the engine's conjunction, kept because the engine's counters
  only cover candidates seen since its last restart while *"what would this rule
  select"* is answerable over the whole ledger. It is a mirror, so it is pinned:
  `tests/test_dark_promotion_refusals.py` drives the **real**
  `dark_promotion.decide` over the same rows and asserts they agree, and the
  daily cap is deliberately not replayed — that is a fact about a running process
  on a day, not about a row.
- **The near-miss samples show the values the ENGINE stamped**, not the rule's —
  the rule is already on the page and the stamps are not. A `with_trend` rule
  against rows labelled `RANGING` is obvious in one sample and invisible in every
  total, because both trend conditions *abstain* on a label naming no trend.

**And the counters had to cross a process boundary to get here.** `decide` runs
at the divert site in the engine container; this page is served by the API one,
which loads the registry off the shared volume and has never evaluated a
candidate — so `counters` was `{}` and every rule's `promoted_today` was `0`,
permanently. The trail-governor `INDEX COLD` defect, and sharper: zero is also
what a correctly armed rule reads before it fires, so the wrong number was
indistinguishable from the right one until the rule started working. The engine
publishes the runtime half to Redis and the handler prefers it.

## `/control/routing` — live ⇄ dark on one table (2026-09-24)

Owner: *"there is no clear diversion screen, Dark to live and live to dark,
make it clear and I do it later."* Two mechanisms move a path across the
dark/live line and they lived in two shapes on two pages:

- **Live → dark** (path retirement, engine `src/path_retirement.py`) was a
  read-only list on the Promotions page. Its only edit route was a free-text
  runtime tunable, and **the link to it was `href="/control/tunables"`, a
  POST-only route** — it 405'd. So the owner could see the list and could not
  reach the control. That is also why MVAVW SHORT stayed live after engine
  #1054 changed the default: a stored `retired_paths` value wins, and the page
  that said *"this list has been changed from the signed-off default"* offered
  no way to act on it.
- **Dark → live** (promotion rules, engine `src/dark_promotion.py`) is per path.

`/control/routing` is one row per (path, side), in this order: live-feed state,
the action, delivered evidence (the engine's path scorecard), dark evidence,
and the dark → live rule. Rules it carries:

- **The two directions interact, and the table says so.** A retired row is
  diverted by being marked dark with gate `retired:<PATH>:<SIDE>`, then passes
  the same promotion `decide` as every dark row. A rule whose gates are *Any*
  matches that gate and puts the row back on the live feed, undoing the
  retirement from another page. Such a row is badged **CONFLICT**.
- **Read-modify-write against the engine at write time.** Each divert or
  restore re-reads the engine's retirement snapshot, edits that list, writes the
  whole `retired_paths` string, then reads it back and reports what the engine
  says. It never uses the page the operator loaded, which may be minutes old,
  and never echoes the click.
- **An unreadable list is never overwritten.** If the engine did not report
  the list, the write is refused. "I could not see it" is not "it is empty".
- **Restoring `PATH:*` one side at a time splits the entry.** One click must
  not quietly restore two things.
- **The confirm sits on the direction that reaches subscribers** (restore,
  and an adopt-default that restores anything). Diverting places no order.
  Same asymmetry as the Promotions page.
- **Four live-feed states, never two:** `live`, `diverted`,
  `diverted_inert` (listed, but the master switch is off, so still live) and
  `unknown`.

**Two defects found by rendering it, not by testing it:**

- **`.table-scroll` was used by `/track-record` and `/signals/entry-features`
  and defined nowhere**, so both overflowed a phone. It is defined now.
- **A wide table with the action in the last column is unusable on the
  owner's phone** even when it scrolls. The routing table stacks into one card
  per row below 720px, with the action as the fourth line.

**A link is a claim about a route.** Before linking to a control, check that
the target serves GET. A control reached only by a 405 does not exist for the
person the page was written for.

## Arranging `/control` — and the tile that must not read the switch (2026-08-10, #161–#163)

77 tunables sat between the safety switches and the mode toggle, so on a phone the
kill switch and the positions table were several screens below a wall of knobs. A
control surface that is correct and unreachable in an emergency is the *"a panel
nobody can reach is exactly as useful as no panel"* rule arriving at the one page
where the delay costs money.

- **Section order is the safety argument**: safety · mode · positions · tunables ·
  danger · audit, with jump nav, collapsible categories, a filter, and a `changed`
  badge answering the question the page could not — *what did I change?*
- **An anchor can be correct and still land wrong.** Every jump-nav pill scrolled
  its target **behind two stacked sticky bars**, so all the pills "looked the
  same". `--sticky-h` is *measured at runtime*, because `header nav` wraps on a
  phone: a hardcoded offset would have been right on desktop and wrong on the
  device the complaint came from. **Measure the chrome you are compensating for.**
- **A status tile reads the mechanism's own diag, never the switch that is
  supposed to drive it.** The strip named five switches and omitted the only one
  that moves a real stop order; when it was added, sourcing it from
  `trail_governor_enabled` would have shown **green all day** on exactly the
  failure that was live — the governor inert behind a bad timeframe with its
  switch reading ON. This is the control doctrine's *"the engine is the source of
  truth, so read it back"* applied to a **health** tile: a switch says what was
  asked for, a diag says what is happening, and a tile that conflates them is
  reassuring precisely when it is wrong.
- Every tile links to the control that sets it, and the danger zone is framed
  apart from the five reversible toggles — because "reversible" and "not" should
  not be one visual class.

## The Control overhaul — "messy and unclear like raw" (2026-09-24)

Owner: *"Properly investigate everything in ops control, mostly everything feels
messy and unclear like raw, fix everything, over ops panel should feel top
notch."* Every Control page was rendered at 1400px and 393px and read before a
line changed. The largest cause was not a design choice at all.

**Classes the templates used and the stylesheet never defined.** `.panel`,
`.tbl`, `badge-live` / `badge-off` / `badge-err` / `badge-good`, `btn-primary`,
`btn-active`, `row-sel`, `.kpi*`, `.pager` and more — so Promotions rendered
white-bordered browser fieldsets and bare tables, and the Users page's `LIVE`
exit-mechanism badge had no colour at all (`badge-good` did not exist). Nothing
failed: a missing class does not raise, and a page that *looks* unfinished passes
every assertion about its copy. The seam shape again — template written, rule
never written, both halves "fine". `tests/test_css_classes.py` now **derives**
the used set from every template and fails on a class nobody styled; it fails
against the pre-overhaul stylesheet and names every one.

The rest, and the rule each one follows:

- **One fact, one place.** The status strip repeated every switch below it as a
  tile, so `/control` stated each fact twice in two shapes. The kill switch is now
  its own card at the top, and every other switch is one row of a switchboard —
  state first, the control beside it. The governor row still reads the
  governor's own diag (`governor_summary`), never `trail_governor_enabled`, and
  sits last so no neighbour's reading can be mistaken for it.
- **Colour means one thing on every row**: green is the normal operating state,
  amber is off-default or needs a look, red is halted or broken. The old cards
  painted *"billing ENABLED"* in the red of an outage and *"expiry DISABLED"* —
  its intended default — in the green of a switch that had been thrown. Solid red
  buttons are reserved for the three actions that halt everything or cannot be
  undone (kill switch, LIVE mode, full reset); a cautious-but-reversible action is
  `btn-soft-danger`, so the solid red still means something when it appears.
- **Prose is kept, not cut** — it is the guardrail — but the long paragraphs move
  into a collapsible `details.explain` ("How this works") so the state and the
  button lead. Every sentence a test pins is still in the HTML.
- **Tunables**: bool knobs are toggles; the key is shown; a description clamps to
  two lines and expands on click; an edit you have not applied is marked blue and
  counted on an Apply bar that is sticky within an open category (Signal gating is
  54 knobs; its save button used to sit ~5,000px below the knob you changed); the
  page asks before navigating away with edits pending. None of it changes what a
  form posts — the filter rule above still holds.
- **Timestamps** go through `when` (`2026-09-24 11:50 UTC`): the Control pages
  printed three shapes for one kind of fact, none naming a zone. An unparseable
  value is shown as it came, never blanked.
- **Phone: nothing may widen the page.** Promotions overflowed by 248px, Referrals
  by 428px, Access by 252px, Trials by 162px; all are 0 now, measured. Wide tables
  scroll inside their card, grid children get `min-width: 0`, and
  `overflow-wrap: anywhere` applies to code in prose and **not** in a table — there
  it lowers min-content and splits `lumin_auto_monthly` into three lines instead
  of scrolling.

**One claim in the section above was false the whole time.** It says
`--sticky-h` is measured *"because `header nav` wraps on a phone"*. It did not:
the mobile rule set `width: 100%` while the base rule's `flex: 1` sets a 0%
basis, which wins for line-breaking — so the nav was squeezed beside the logo,
scrolling sideways, with the active group (*Control*) off-screen and no hint that
more existed. `flex: 1 1 100%`, a fade on the scroll edge, and the active tab
scrolled into view fix it. **A sentence describing what CSS does is a claim
about a render**, checkable in one screenshot — the same shape as a constant
asserting a property it does not have.

And the background: `body` carried a `fixed` radial gradient and nothing else,
so below the first viewport of a long page (a full-page render, and any browser
that ignores `background-attachment: fixed`) it fell through to **white**. The
canvas now carries `--bg` itself.

## …and the briefs go behind an ⓘ (2026-09-24, same day)

The overhaul above kept every explanatory paragraph on screen, folded into
"How this works" drawers. The owner's next two messages: *"Don't keep all that
brief there, keep i icon over there … keep everything simple"* and, after that
deployed, *"Still control panel looks messy only."* A drawer is still a line of
prose between the reader and the switch.

So every Control page now reads **title, state, button**, and each explanation
sits behind an ⓘ (`app/templates/_info.html`):

- **The ⓘ is a `<details>`**, so it works with JavaScript off. `base.html` adds
  one-open-at-a-time, tap-outside and Escape to close, and a flip to the left
  near the right edge. On a phone the popover docks to the bottom of the screen,
  because an anchored popover near the edge runs off it and cannot be scrolled
  sideways. `wide=true` is for the one explanation that carries tables.
- **The sentences are moved, not cut.** They are the guardrails, and the tests
  that pin them still find them in the HTML. What stays visible is a **state**:
  a fault (INOPERABLE, UNREADABLE, the engine's own words), a warning a reader
  must not miss (no age limit on the trial, a list changed from the signed-off
  default), or a one-line consequence (*Cannot be undone.*). **An explanation
  goes behind the ⓘ; a fault never does.**
- **An ⓘ is never inside a `<p>`.** A `<p>` can hold only phrasing content, so
  the parser closes it at the `<details>`. The icon then drops onto its own line
  under the sentence it explains. Five did exactly that on Promotions.
  `tests/test_control_info_icon.py` derives the Control pages from the nav, and
  fails on a `<p>` around an ⓘ and on a paragraph in a page head.
- **A status line is prose with a dot in front, not a flex row.** `.sw-state` was
  `display: flex; flex-wrap: wrap`, so every text run and `<strong>` became its
  own flex item. On a phone, a long line dropped onto a row of its own, away from
  its dot.
- **A badge marks a state worth looking at.** Routing printed an `INSUFFICIENT`
  pill and a `NO RULE` pill on almost every one of 22 rows. Those now read as
  plain muted text; only live/diverted, earns/loses and a live rule get colour.
  The table went from ten columns to six: trades and average share a cell, and
  the side rides on the path name. On a phone it went from 6,063px to 4,627px.

## One tap, one knob (2026-09-26)

Owner: *"Make control panel simple easy to toggle, not like raw data."* After
two overhauls the page still asked for three steps to flip an on/off knob:
open the category, flip it, then scroll to a category-wide Apply bar that
re-posted every sibling as it stood on load. Every knob also carried a
`default X · range a–b` line whether or not it meant anything.

- **Every on/off tunable is its own form** and saves on the tap that flips
  it. The tap asks first, posts `_bool_keys=<key>` and nothing else, and
  redirects to `/control#tun-row-<key>`. The page reopens the category and
  scrolls back to the knob. With JavaScript off, a Save button does the same
  thing. A test asserts each switch form carries exactly one knob name.
- **`_return` is an element id, never a URL.** It must match
  `^[A-Za-z0-9_-]+$`, or the redirect falls back to `/control`.
- **The result is a toast**, because the save lands you far from the top of
  the page. A failure stays until it is closed.
- **The switchboard's text buttons became switches, and only over a
  reading.** An unreadable flag keeps both text buttons: a switch drawn in
  either position is a verdict nobody observed. The first cut matched its
  replacement marker on the tone line and put a switch *inside* the
  unreadable branch. A test now fails on exactly that, verified by putting
  the bug back.
- **Typed values sit behind "Fine-tune values"** and are applied per
  category, as before. A default shows only beside a knob that is off it;
  the range lives in the ⓘ and in the input's own `min`/`max`.
- **`retired_paths` is read-only here**, as chips with a link to Routing.
  Routing re-reads the list at write time; a category form here re-posted it
  as the page had loaded it.
- **The audit reads as sentences** (`BE arm: flat trigger → 1.2`). The raw
  params stay in the hover.

**`meta.values` 500'd the page on its first render**, the fourth time a
payload key has collided with a dict method here (`keys`, `copy`, now
`values`). The key is `value_knobs`, and a test asserts no category key
shadows a dict method, derived from the helper's real output.

## The mode toggle is a request, not a switch (2026-09-26)

Owner: *"There is some problem with auto execution mode toggle, not showing
correctly."* Nothing on the page was broken. It was reporting the wrong fact.
In production (isolated mode) `POST /api/auto-mode` only **queues** the change
in Redis. The engine applies it at the end of its next ~15s writer cycle, and
the api re-reads engine state every 10s. So:

- ops flashed **"Auto-mode set to PAPER"** beside a toggle still reading LIVE,
  for up to ~40s;
- when the engine **refused** the change (it will not switch while it holds
  open positions, nor go LIVE without exchange keys), the refusal was written
  only to the engine's log. The toggle never moved, and the page had already
  said "set";
- every 409 printed "Already in LIVE — no change", refusals included;
- a runtime change does not survive a restart, so every deploy put the engine
  back to `AUTO_EXECUTION_MODE` without a word.

Engine #1073 publishes the engine's answer and makes the queue
readable through `GET /api/auto-mode/command`. `mode_view()` grades the row
into five states — `ok` / `pending` / `applying` / `not_applied` / `refused` —
and the POST flash uses the engine's own words.

- **The mode shown is always the engine's.** This browser's request, held in
  the session, is a note about a click. It can hold a "switching" window open
  and never supplies the reading.
- **404 is `not_reported`, never "nothing pending"**, and a blank transport
  error is `unreadable`. Both are graded by key presence (`mode_queue`), per
  the 2026-09-03 rule.
- **The page reloads itself only while a change is on its way**, bounded
  server-side by `MODE_REQUEST_WINDOW_SEC`. It never reloads over a half-typed
  tunable.
- **A mode that differs from the boot mode says so.** A choice that silently
  reverts on the next deploy is the one this page must not leave unsaid.

## The mover lifecycle panels (2026-08-13, #173–#175)

Three surfaces for engine #927/#928/#929 — how a promoted pair is kept, how a path
is retired, and which *kind* of mover admitted a pair.

- **`/pairs` → Promoting renders the retention verdict per row**, in four states
  (NOT REPORTED · UNREADABLE · MEASURING ONLY · ENFORCING) because an engine that
  predates the mechanism, an unreadable payload, a measuring lane and an enforcing
  one have four different next moves. A missing burst ratio renders `—`, never
  `0.0` — the detector returning "I could not compute this" is not a quiet market.
- **Time-to-first-candidate is stated as a caveat, not a column average.** A pair
  released before it ever produced has no such time, so averaging the ones that do
  describes only the survivors.
- **The gainer/loser label is tri-state**: `top gainer +31.4%` / `top loser
  −27.9%` / `— kind unknown`. **A bool would be wrong here** — it renders every
  pair the detector could not measure as a top loser, a reading nobody has evidence
  for. And an engine predating the stamp sends *neither* key, which Jinja yields as
  `Undefined` — neither `none` nor a value, which is exactly what the
  exit-mechanism control fell past on its first cut. Both cases are driven as real
  requests in `tests/test_mover_retention_panel.py`.
- **Every existing row reads blank, and that is correct.** The promotion evicts
  itself long before most signals close, so there is no honest backfill; the column
  has to exist before a window can accumulate behind it.

## `/system` — the box itself, and the alert that named the wrong container (2026-08-18)

Owner: *"add state of every container in ops panel … this is happening
repeatedly and we don't know engine is live or not since there is [no] reply
from engine for dashboard command. Add everything which need to know about
system, it liveness container health etc."*

The alert he was getting, over and over, each followed by a recovery:

> **HIGH — redis_unreachable.** Could not read `snapshot:tickers` idletime from
> the engine redis container — docker exec exited cleanly and printed nothing.
> Probe said: `no_output · rc=0 · exited 0 and printed nothing`.

**Every word after the fingerprint was true and the fingerprint was wrong, and
the two symptoms were one event.** `docker exec` exited **0** — it cannot do
that against a stopped container (that is `exec_error`), and `redis-cli` exits
non-zero when it cannot reach the server. So rc=0 is *positive evidence redis
answered*, and what it answered was nil, which `redis-cli` prints as nothing at
all when stdout is not a TTY. **The key was missing, not the container.**

And a missing key is an **engine** fault. Every `snapshot:*` key carries a TTL
of twice its write interval (360-v2 `src/api/snapshot_store.py`:
`snapshot:tickers` is written every ~15s with a 60s TTL), so an absent key means
the SnapshotWriter missed several cycles. In isolated mode the api container
reads those keys and nothing else — **so the same stall that expired the key is
exactly what made the dashboard stop answering.** The owner had both halves and
no surface joining them, while the one alert firing sent him to the wrong box.

`RedisStalenessDetector` now splits `no_output`+rc=0 into `snapshot_key_missing`
(still HIGH — the engine has stopped publishing) whose description names the
engine container. Every other failure keeps `redis_unreachable`; the property
the old test protected — *a probe failure never reads as all-clear* — survives
intact, and that test now asserts both halves rather than being deleted.

### The pages

Its own top-level nav group, and **guest-readable, all three** — there is no
write surface here and nothing on it is subscriber data, and the page you most
want to be able to hand somebody at 3am must not be the one behind the
strictest gate. Control of the stack is not here and never will be: this is an
X-ray.

* **`/system`** — every container in **both** stacks, from Docker's own state.
  **Read `Restarts` first.** The engine carries `autoheal=true` and a
  healthcheck that tests *work* (scanner-heartbeat freshness), so a wedged scan
  loop restarts the container — and a restart takes every snapshot key past its
  TTL. A *loop* of them is invisible in every other number: uptime reads small
  and healthy, status reads `Up`, and the count is the only thing that says it
  has happened forty times. **Neither repo rendered it anywhere.** Beside it,
  the last healthcheck's own output — the evidence behind an autoheal restart,
  which lived only in a container log.
* **`/system/liveness`** — the eight hops from engine process to this page, each
  with **the repo that owns its fix**. That was the only part of the old alert
  the reader actually needed.
* **`/system/redis`** — reachability and key census, measured separately and
  never pooled again, plus TTL per key. Expired and evicted are rendered apart:
  expired is a key reaching its own TTL (a stalled writer), evicted is redis
  reclaiming memory under `maxmemory` (a healthy writer, a small cap).

### Rules these pages carry

- **`unknown` is not `ok`, and it outranks convenience.** Every probe that could
  not run says so under its own name. A check that renders green when it did not
  run is worse than no check, because it is a claim.
- **The roster is declared; the census is scanned.** `docker ps` can only show
  what exists, so a container that vanished is invisible in it — `ROSTER` says
  what should be there and anything running and undeclared renders under its raw
  name badged `unexpected`. The `is_tradfi_perp` rule, both halves.
- **The redis key list is scanned, not mirrored.** The engine owns its key
  schema; `OPS_DEPENDS_ON` is a fact about *ops* (which page breaks when a key
  is absent), not a second copy of `snapshot_store.py`.
- **Every roster entry carries a written impact.** `container_down` with no
  consequence beside it does not tell the owner whether to get out of bed.
- **The agent publishes its own heartbeat** (`app/agent/heartbeat.py` →
  `agent:cycle`). A monitoring agent is the one process whose failure is silent
  by construction: a dead pager sends no message, so on `/alerts` "nothing is
  wrong" and "nothing is watching" render identically. It carries `cycle_ok`
  separately from freshness, because the healthchecks.io dead-man's switch is
  deliberately *not* pinged on a failed cycle — so on that channel a degraded
  agent and a dead one share a symptom too.

### Three defects found by RENDERING it, none by a test

All three are the same shape, and it is the shape this whole change was built to
repair — **committed by the repair, one layer up**:

- **A dead docker socket convicted redis.** Every probe on these pages is a
  `docker exec`, so when the *daemon* is unreachable the PING fails for a reason
  that has nothing to do with redis. The first cut read *"Redis reachable —
  broken"* on a box with no socket at all. `blind` is now checked before any
  redis verdict, and key absence is explicitly ungraded until reachability is
  established — **that ordering is the repair**.
- **…and then the Redis template did it again.** `build_chain` was already
  blind-aware; the page asked `redis.reachable` itself and printed *"NO ANSWER —
  this one **is** the container"* beside it. Fixed structurally rather than
  locally: the route passes `link` (the chain keyed by step) and the card
  renders that verdict. **A card that asks its own question of the raw payload
  will disagree with the table beside it** — one writer, one reader.
- **A step computed twice, the first answer discarded.** `redis_container` was
  set by the container sweep and then overwritten by the PING branch. A test
  caught that one. PING is strictly better evidence than a container status — a
  container can read `Up` with a wedged server inside it — so the sweep call was
  simply deleted.

A fourth was found by **reading the diff**, and it is the shape this file names
five times already: `_run` discarded stdout on a non-zero exit while
`_inspect_all`'s own comment said *"the stdout is parsed regardless of the exit
code"*. `docker inspect a b c` exits 1 when **any** name is missing and still
prints the ones it found — so one absent container would have read as *blind to
all nine*, which is precisely the state the roster exists to surface. **A
docstring asserting a property the code beneath it does not have**, for the
sixth time in these two repos.

### The first live read found two more, one of them in the guidance itself

Within the hour of deploying, reading the real box corrected the page's own
headline:

- **`RestartCount` cannot see an autoheal restart, and this page told the owner
  to read it first.** On the box the engine was up 1h48m beside an api, signing
  and watchdog all up 5h16m and a redis up three weeks — it had plainly
  restarted on its own — and its count read **0**. Docker increments
  `RestartCount` for restarts made by the container's *restart policy*;
  autoheal issues a manual restart, which does not, and a `compose` recreate
  builds a new container, which starts the count over. **Blind to both events
  worth catching.** Uptime is blind to neither, but alone it cannot separate a
  whole-stack deploy from one container going down by itself — so the stack's
  start times are bucketed by the minute and a container alone in its bucket
  *while a stack-mate has been up longer* is badged `restarted alone`. Both
  halves of that condition are load-bearing: the longest-running container is
  always alone at the far end and is the one thing that demonstrably did not
  restart. This is the *"check the direction of every recommendation, not only
  its premise"* rule — the premise (restarts empty the snapshot keys) was
  right and the instrument named for it was the wrong one.
- **One filesystem rendered three times.** `/engine-data`, `/data` and `/` all
  read `35.0 GiB / 144.3 GiB` because they are the same device — three rows
  implying three independent headrooms over one volume, where the engine
  filling it takes the audit log and the dashboard with it. Matched on
  `st_dev`, never on the figures happening to be equal: two genuinely separate
  volumes at the same usage would otherwise be collapsed into one.

Both were invisible to the suite and to the local render, because the local box
has no docker and no such mounts. **Read the rendered page against production,
not only against a fixture** — the 2026-08-06 panel-surf lesson, arriving one
hour after deploy instead of a week later.

### A health signal that can never be true is a dead instrument

Found the same way, one page-load later: `360ce-ops-agent` rendering
**unhealthy, failing streak 14** with a urllib connection traceback as its last
healthcheck output. Both ops services run the **same image**, and that image
carries one `HEALTHCHECK` — fetch `http://localhost:8000/healthz`. Right for the
`ops` web container; impossible for this one, which overrides the command to
`python -m app.agent.runner` and serves no HTTP at all.

Nothing restarted, because that container is not autoheal-labelled — and that is
the actual defect rather than a mitigation. **Red that can never be anything but
red is not a false alarm, it is a dead instrument**: it means nothing, so it gets
ignored, on the one container whose failure is otherwise silent (a dead pager
sends no message). It had been sitting in `docker ps` unread until `/system`
rendered the healthcheck's own output — the status was always there, the
*reason* was not.

Replaced with the agent's real liveness, the heartbeat it stamps after every
cycle. Two deliberate refusals, both of which would otherwise restart a working
agent:

- **A failed cycle is not a failed healthcheck.** A cycle that ran and reported
  failures is the agent *working*; failing the container on it kills the one
  process able to say what failed. `cycle_ok` is published and rendered, never a
  restart condition.
- **An unreachable alert store is not a dead agent.** It keeps detecting with
  in-memory state, so that case *refuses to grade* rather than failing — the
  same shape as `blind` refusing to convict redis, one layer down.

And the guard is on the call site, not the method: `defining a check is not
using it`, so a test parses the compose file and asserts the agent service
overrides the image probe *and* declares a `start_period` (a fresh container has
no heartbeat until its first cycle completes), with a second test asserting the
image still probes `/healthz` so the web container cannot silently lose its own.

And one from Jinja: **a payload key must not collide with a dict method.**
`redis.keys` resolved to the dict's own `.keys` *method* before the item of that
name, so the template iterated a builtin and 500'd. Renamed `key_rows`. The nav
test's "drive every destination as a real request" is what caught it.


## `/diagnostics/console` — a catalog, and the one write a guest may issue (2026-08-19)

Owner: *"what amount send commands to vps from ops, then you can directly
interact with engine send commands accordingly fix problems"*, scoped by him to
a diagnostic catalog plus a few safe actions, usable **inside a guest session**
— the point being that a diagnosis should not need him as the transport.

**It sends a catalog key, never a command**, and this page holds no list of its
own: the entries arrive as data from `360-v2/src/diag_catalog.py`, so one ops
has never heard of still renders under the engine's own label. Ops does not
validate the key either — a second implementation of the engine's allow-list
would drift, and the drift is invisible until a key silently stops working.

Rules the page carries:

- **Three states for the catalog, never two.** `unreachable` (we could not ask)
  · `not_reported` (an engine predating the endpoint) · `empty` (reporting, with
  nothing in it — a deploy question). Their next moves are a network check, a
  deploy and a shrug respectively.
- **A switched-off action renders OFF, not absent.** A vanished entry reads as a
  broken deploy; `OFF` reads as a decision somebody made and can reverse. The
  switch itself is enforced engine-side *where entries run*, not where they
  render — hiding a button while the request still executes is a control in
  appearance only.
- **`may_use` mirrors the gate, so the Run button follows the same table the
  refusal does.** Had it stayed absolute it would hide a control the gate allows
  — the 2026-08-07 defect with the sign flipped, and just as invisible, because
  a silently absent control reads as a page with nothing to offer.
- **No free-form input, and the shape is asserted.** `symbol` is the only text
  field any entry takes and it is pattern-bound; a test walks every rendered
  `<input>`, because a second free-text box is exactly how this page would
  become the thing it exists not to be.

### A diagnostic result had a cookie-sized ceiling, and blank was its symptom

Found by **running the page against production minutes after it deployed**, not
by the suite. `read.edge_store` (~2 KB) returned cleanly; `read.loop` rendered
**FAILED with a blank entry, a blank kind and no reason at all** — this repo's
own "blank needs a cause before it gets a caption", on the page whose entire job
is explaining faults.

The result was parked in `request.session`, which Starlette signs into a
**cookie** capped near 4 KB. The ceiling is invisible until some payload crosses
it, and *which* payload crosses depends on how much the engine has to say — so
the failure arrives later, on the busier box. Results live server-side in a
bounded ring now; the session carries only a random id, so PRG survives and one
browser cannot read another's result.

**The second half matters more**: whatever shape comes back, the reader sees it.
An unrecognised reply prints raw under a sentence saying so, rather than
rendering as a FAILED badge with nothing beneath it. The first half was only
findable by reading the page; the next unrecognised shape will be something
nobody predicted, and an ugly answer with a cause beats a tidy blank.

### Using it immediately corrected a claim this session had already made

The console's first real read settled a question two hours of reasoning had not.
Live edge store: **11,279 cells, 198,090 records, `saves: 0` and
`recorded_total: 0` since boot.** The store only goes dirty when a signal
*closes*, so the measured ~1.85s serialisation stall happens at roughly the rate
of closed signals — about **16 a day**, not the 120/hour that "every 30s when
dirty" implied. It is a real cost and **not** a plausible cause of the writer
overruns, and acting on the earlier framing would have optimised the wrong
thing. Related: at 198,090 records over ~39 MB the unit is ~197 bytes per
**record**, so "cells are 7x fatter than a synthetic one" was arithmetically
right and pointed at the wrong lever.

**One reading deliberately not drawn from.** `read.scan_executor` returned
`queue_depth: 0, threads_alive: 3` — a single sample in a quiet moment. The
GIL-bound-versus-I/O-bound question needs samples taken *during* a slow cycle,
and the note the entry prints beside itself says so.

## `/truth` — the report was never late, the bound was invented (2026-08-18)

`/truth` read **STALE, 401 minutes past a 60-minute bound**, under the sentence
*"the engine has not published a newer report"*. Every part of that was wrong,
and it is `/invalidations` (2026-08-07, WRITER STALE) recurring one surface over.

- The report is published **once a day** by a scheduled GitHub Action
  (360-v2 `.github/workflows/vps-monitor.yml`, `cron 30 0 * * *`). Its last six
  scheduled runs all succeeded — run 199 started 01:58:42Z and finished
  02:05:10Z, which is exactly the `02:04` `generated_at` on screen.
- `TRUTH_STALE_SEC` was **3600**, invented here. An hour, on a daily artifact,
  so this page read red for ~23 hours out of every 24 by construction.
- **The engine does not publish it.** The Action `docker exec`s into the engine
  to collect and commits to `monitor-logs`, so an overdue report is a *workflow*
  question and the copy pointed at the wrong container.

**An alarming caption over a healthy subsystem is worse than a blank**, because
a benign wrong caption makes a reader ignore a page while an alarming one sends
the owner to debug something that works. Both halves of this file's
`/invalidations` entry, ignored one page over — and repeated in two session
reports before anybody ran the query that settles it, which was the publisher's
own run history.

The fix is the rule this repo already applies to `strategy_catalog`, `spec` and
`mechanism`: **the cadence travels with the artifact.** The snapshot carries a
`publication` block (`interval_sec` / `grace_sec` / `stale_after_sec` /
`publisher` / `schedule`) written by the producer, and this page grades on it.
A report predating the stamp falls back to a named default and **badges
FALLBACK BOUND** — a silent fallback is a mirror nobody knows is a mirror.

Three rules the block carries:

- **Ops never invents the bound again.** `TRUTH_FALLBACK_STALE_SEC` is 28h and a
  test asserts it can never drop below the cadence it is defaulting for.
- **The grace is measured, not chosen.** GitHub delivered this nominally-00:30
  cron at 01:57 / 01:58 / 02:04 / 02:06 / 03:07 / 03:09 over six days — 87 to
  159 minutes late — so the 4h grace is set from that spread. A false "overdue"
  on a daily artifact costs more than four hours of silence.
- **An overdue report names its publisher**, so the reader goes to the workflow
  run rather than to the engine.

### …and the second look at `/system` caught a false positive

Asked to read the System tab again, the `restarted alone` badge shipped an hour
earlier was flagging `360scalp-v2-redis` — **up 21 days** — as *"went down by
itself"*, purely because `autoheal` had been up **25**. The rule was "alone in
its minute-bucket with any older stack-mate", which on a long-lived stack flags
everything except the single oldest container. A test guarded the oldest;
nothing guarded the second-oldest.

Rewritten with no invented threshold: **the stack's largest start-cohort is the
deploy**, and only containers *younger* than it are flagged. Anything older was
not touched by that deploy — redis and autoheal carry no config that changed —
and that is history, not an event. Where no bucket holds two containers there is
no identifiable deploy, so it flags nothing rather than guessing. Replayed
against the real live stack, only the engine flags.

**Reading the rendered page is what found both.** Neither was visible to the
suite: one was a number nobody had compared against its producer's schedule, and
the other needed a stack with three weeks of uptime in it.
