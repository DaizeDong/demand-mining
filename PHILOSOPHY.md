# demand-mining, Design Philosophy

## The Model Proposes, Local Code Decides

Community feedback mixes requests, workarounds and repeated reports, and a model is good at
reading them. It is not trusted to rank them. Grounding, scoring, evidence admission, cross-day
deduplication and delivery state run in local code (`extract.py`, `score.py`, `dedup.py`,
`verify_gate.py`, `run.py`), so the same inputs give the same ranking and a fluent proposal never
becomes a demand on confidence alone. A quote that cannot be found in the redacted source is
rejected. The rejected alternative is letting the model rank or score directly, which reads well
and cannot be reproduced or audited.

## Protect Before Interpreting

Redaction and HMAC author pseudonyms run on every message before any model call or write. The
redaction is pattern-based: it removes structured personal data and supported name and address
forms, and it cannot promise to remove every name or private fact. Because of that limit, real
observations, pools, digests and receipts live only in a PRIVATE companion repository. Every write
is path-checked into that companion with no fallback into this repository, and an unset companion
is a write error. Egress is checked again before delivery: the daily headline carries no URL or
handle, and the full evidence stays in the private archive. The rejected alternatives are trusting
redaction alone, and a more convenient headline that links back to the conversation.

## Jobs Over Literal Features

A user's literal feature request is the least reliable part of the message. Extraction translates
each request into the job behind it (literal, job, emotion), and implicit demands from anxiety and
habit are kept in their own track instead of being dropped. The rejected alternative is a backlog
of literal asks ordered by who spoke loudest.

## Ranking Questions Stay Separate

RICE orders effort-adjusted opportunities, Opportunity measures unmet need, WSJF measures urgency
and Kano names the need type. Each answers a different question, so each is computed and shown on
its own. RICE Confidence is mechanical (source tier times cross-validation) and Effort is clamped,
so a small divisor cannot inflate a score. Evidence counts distinct authors, so one person
repeating a message does not make a demand. The rejected alternative is one blended score, which
looks calibrated while its inputs are not.

## Completion Means a Confirmed Delivery

A run is complete only when its delivery has a confirmed receipt; then the watermark moves. Retries
reuse the saved plan and receipt, and an uncertain send waits for reconciliation instead of being
sent again or marked done. Already-delivered demands are suppressed unless a material change
resurfaces them. This trades a possible late digest for never losing a day's window and never
pushing the same demand twice. A process that exited 0 is not proof of delivery.

## An Empty Day Is a Valid Result

The daily cadence does not require a nonempty digest. When collection and classification finished
and nothing passed grounding and admission, the output says so (`今日无合格新需求`). Collection,
model or validation failures are failures, never an empty day. The rejected alternative is filler
suggestions that keep the channel busy.

## Reuse Owners, Keep Gaps Visible

demand-mining owns demand-specific Discord collection (the REST tap and the gateway daemon) and the
local deterministic tail. Model calls go through the installed `llmcall` routing, and the shared
ledger is used only through the schedule-reminder CLI, never by opening its database. Competitor
status and hotspot evidence are not collected automatically; they stay listed as gaps in the
README and [ROADMAP.md](ROADMAP.md) rather than implied by delegation prose.
