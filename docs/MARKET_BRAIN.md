# Market brain: the hidden AI test

Once an hour a scheduled Claude session (the owner's subscription, no paid API) reads the market and
the news, forecasts Bitcoin and may choose an imaginary action. The engine records and scores it and
otherwise ignores it. Engine: 360-v2 `src/market_brain.py`. Prompt: 360-v2
`docs/MARKET_BRAIN_PROMPT_V1.md`. Results: `/signals/market-brain`.

## The door: `POST /mcp`

| Tool | Engine catalog key | Writes |
|---|---|---|
| `market_pack` | `read.brain_pack` | no |
| `event_memory(kind, symbol, text, limit)` | `read.brain_memory` | no |
| `scoreboard` | `read.brain_report` | no |
| `submit_review(review)` | `action.brain_submit` | one review, in the test's own file |

`submit_review` needs `DIAG_ACTIONS_ENABLED` on the engine (on by default).

## The credential

- **Mint:** Control → Access → *Market brain tokens*. Shown once; only its hash is stored. A token
  lasts 7, 30 or 90 days, and an expired one makes every run fail, so renew it before then.
- **Store:** as a **network secret** of the environment the task runs in: host `ops.luminapp.org`,
  header `Authorization`, value `Bearer <token>`. Never in a repository, a prompt or a chat.
- **Revoke:** on the same card, effective on the next call. Every call is in the access log as
  `machine:<label>`.
