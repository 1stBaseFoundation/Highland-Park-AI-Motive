# Factory — Highland Park AI Motive

A BAND Desktop dark factory for the Exposure track: a driver dispatches one
stage at a time into a BAND room, five standing seats build it with no human
steering during the run, and the driver accepts only on independent check
evidence. Task detail lives in the dispatched spec; mandates stay generic
and are checked by `tools/check_mandate.py` plus the event harness.

Read `docs/BAND.md` first. Its mechanics decide this design: recipients only
see messages that mention them, BAND executes nothing, and there is no
built-in orchestration — so every handoff repeats the full context its
recipient needs, and the protocol below lives in the mandates.

## Seats and decision rights

| Seat | Model (OpenCode via OpenRouter, `:free`) | Owns |
|---|---|---|
| Coder (lead) | Nemotron 3.5 Super VL | Stage outcome, integration, decisions, implementation, final report |
| Coordinator | Nemotron 3.5 Super VL | Stage closure gate (packet quoting both PASSes at one revision → CLOSED confirm or revisit), records, hourly-tick chases (one chase, then a recorded blocker) |
| Accountant | Nemotron 3.5 Lightning | Fork costing: cost, blast radius, reversibility, single-responsibility fit, bench evidence, web research (Exa MCP) for external facts |
| DevOps | Nemotron 3.5 Lightning | Static checks, unit/edge tests, isolated prototype + harness verdicts, clean-extraction artifact launch, cleanup, refactors, 300-line limit, modularity, final committed state |
| Tester | Nemotron 3.5 Super VL | Validation: black-box UI/API automation against acceptance criteria, edge/boundary and stated non-functional checks, findings with severity, scope-gap reports, defect retests |

```mermaid
flowchart LR
    H[Human dispatch] --> C[Coder / lead]
    C -->|batch of 4-5 items: frozen candidate + checks| D[DevOps]
    D -->|BLOCKED| C
    D -->|PASS + revision + test order content| TE[Tester]
    TE -->|PASS / FAIL findings / SCOPE GAP| C
    C -->|closure packet: both PASSes quoted at one revision| CO[Coordinator]
    CO -->|CLOSED confirm or revisit| C
    C <-->|fork consult side-channel| A[Accountant]
    R[Hourly routine tick] --> CO
    CO -->|one chase to the quiet seat| C
    C -->|final report after CLOSED| H
```

Rules that keep the room judgeable: the per-batch loop is flattened one-way —
Coder hands only to DevOps (batches of four to five checklist items, or a
blocked item); DevOps returns BLOCKED to Coder or forwards its PASS (with
revision and test-order content) to Tester; Tester verdicts only to Coder.
Coder sends Coordinator one closure packet per stage (both literal PASSes at
one revision); Coordinator confirms CLOSED or returns a revisit. Mentions
are escalations: a seat writes @Handle only when that seat must act, never
in passing prose. Status claims are not work. Accountant is a
Coder-Accountant side-channel. Coder owns the tick: on an
operator-scheduled routine tick it compares outbound handoffs against
verdicts received and, if the seat owing the next ring message has been
quiet a full interval, sends that seat one chase restating the pending
item (no new work); a verdict already in, a busy seat, or nothing
pending settles silently with no status text. Recommendations are followed by default or the deviation is
recorded with its reason; DevOps PASS requires its own isolated run of the
committed revision, never the Coder's summary, and verdicts are binary with
no deferred or build-level pass; a stage closes only on a DevOps PASS and a
Tester PASS at the same revision, confirmed in a Coordinator CLOSED message.
Every seat passes work it does not own instead of doing it. After dispatch, no seat asks
the human for input, approval, or decisions; blockers are recorded as the
stage outcome.

All seats run the OpenCode runtime inside BAND Desktop (enable under
Settings → Integrations; Band spawns the `opencode` CLI — never the Desktop
GUI executable). Models are set explicitly per seat in the Desktop runtime
step, never “follow default”. Provider credentials live in OpenCode’s local
auth store, outside every repository.

## Quality gates in the factory

The gates in `docs/QUALITY-GATES.md` are executed by the DevOps seat:
Gate 1 static checks and Sonar sweep on changed files; Gate 2 full regression
suite, tests for new behaviour written by DevOps in the same change,
changed-file coverage thresholds with stated exemptions; Gate 3 proof-logs in
development runs only — in the unattended run the evidence is the harness
report and the committed revision posted in the room. Where available,
DevOps invokes the `code-quality-gates` and `syntax-quality-gates` skills for
procedure; the DevOps mandate carries the same gates inline and is the
authoritative copy for anyone standing the factory up elsewhere. Each
repository root carries an `AGENTS.md` pointer so every seat auto-loads the
responsibility matrix and the rule to re-read sibling mandates. Factory gates alongside:
mandate genericity at 0 findings, clean-container isolated start, no secrets
in git or in the room log. A red gate is a blocked verdict naming the failing
command, and the Coder routes on it.

## Running it

Prerequisites: BAND Desktop signed in with OpenCode enabled and connected to
OpenRouter; Python 3.12+ venv with the kickoff harness; running Docker daemon
(see `docs/DOCKER.md`). Rehearse on the unscored toy track first
(`python -m harness run --track toy ...`), record bench metrics, then run the
submitted run in a fresh room and fresh result repository. The Tester seat
also needs host Playwright with Chromium (see `docs/TESTER.md`).

## Reuse statement

- **Event kickoff kit** (`band-ai/starfield-buildathon-2026`, Apache-2.0):
  participant guide, Exposure/toy specs, and the `harness` CLI are organiser
  tooling used as-is to check stages; no kit code is shipped in our service.
- **Design patterns adapted** from `coleam00/ai-software-factory` (MIT):
  evidence-checked verdicts (a checker’s line must cite output it produced
  itself), an independent reviewer distinct from the implementer, frozen
  scope/progress records, and watching one full rehearsal lap before any
  unattended run. Patterns only — no Archon or GitHub-queue machinery.
- **Exa MCP** (`https://mcp.exa.ai/mcp`, free tier, attached to the
  Accountant seat only): web evidence inside enumerated forks (dependency
  version facts, official documentation), sources cited in lookback
  entries. No predefined rate limits are published, so the mandate bounds
  retries (30s/120s/300s, three at most, silent) and defers to local sources
  with lower confidence flagged when the budget is spent. A dedicated
  Researcher seat was considered and deferred: promotion threshold is toy
  evidence of standalone multi-turn research outside forks.
- **BAND Python SDK** (`band-sdk[langgraph]==9.3.0`): legacy offline
  rehearsal seats in `agents/` only; the submitted seats are Desktop-owned
  OpenCode runtimes, so the submission needs no SDK.
- **Playwright** (open-source, Apache-2.0): already installed on the driver
  machine (Windows Python 3.12, Playwright 1.59.0 with headless Chromium
  verified; the WSL2 harness venv uses the kit's 1.63.0). Reused as
  black-box UI automation tooling by the **Tester** seat (see
  `docs/TESTER.md`); Tester writes and runs its own scripts through its
  shell. **No MCP browser server is attached** — official Playwright MCP was
  evaluated and intentionally not added, because OpenCode MCP config is
  shared by all seats on the machine and scripted runs leave reproducible
  evidence in the repo. Playwright is not shipped in any `stage-N/` folder,
  is not installed in any stage Docker image, and the submitted service has
  no dependency on it. API validation uses Python standard library HTTP
  calls; no Selenium or other test framework is used.
- **Rate-limit guard** (`tools/plugins/rate-limit-guard.ts`): a local OpenCode
  plugin, copied into each working copy's `.opencode/plugins/` by
  `tools/sync_mandates.py`. No external package or service: it uses the
  runtime's own session hooks to pace model requests 3-4 s apart per session,
  retry transient provider failures with capped backoff (honouring
  `retryAfterMs`), and re-issue HTTP 429/5xx responses so a rate-limited turn
  is not lost. Added after BAND's ACP client abandoned turns on
  `provider.rate-limit` (HTTP 429); BAND exposes no per-agent rate limit or
  tool-call pause setting.
- **Coordinator guard** (`tools/plugins/coordinator-guard.ts`): a local
  OpenCode plugin, synced the same way. It identifies the Coordinator session
  and hard-blocks `write`/`edit` (except its own lookback file) and
  non-read-only `shell` at the tool boundary, logging detections, blocks and
  a one-per-session delivery diagnostic to `.opencode/coordinator-guard.log`.
  Added 21 Dec after a rehydrated, misconfigured Coordinator session ignored
  its mandate and wrote stage code: prompt-only constraints on a cheap free
  model are not enforcement. Note: BAND does not deliver seat instructions
  inside the OpenCode system entries, so identity detection was reworked
  from logged evidence (see `docs/BAND.md`).
- Everything else is Python standard library (demo service, mandate checker,
  protocol helpers). Models: free OpenRouter Nemotron variants listed above
  on a 1,000/day account; measured spend/time is reported per run. Local-model
  fallback (Ollama via OpenCode) is documented in the participant guide terms
  and was not needed.

## Status

- Five mandates recorded (each ≤400 words, lean structured format) and genericity-clean;
  Desktop/OpenCode provider path verified live; test room seat exchange
  verified. Timekeeper seat retired 20 Dec: Coordinator owns the activity
  record and the hourly tick chases.
- Pending: bench round on the five-seat ring with the rate-limit guard and
  new mandates, toy rehearsal, submitted run. See `docs/PLAN.md` for the live
  checklist. Coordinator owns stage closure and records; Coder owns the
  tick check and one-chase rule; tick message goes to `@Coder` only.
- Measured usage (OpenCode seats do not appear in harness `usage.json`,
  which reads Claude Code/Codex logs only - 0 sessions counted there;
  totals below are from the local OpenCode session store for the
  `1st-build` bench working copy, 21 Dec): Nemotron Ultra free 260,551
  input / 10,386 output tokens (40 sessions, pre-21-Dec seats); Lightning
  free 160,020 / 4,918 (13 sessions); Intellect-4 free 70,985 / 7,032
  (19 sessions); Super VL free 12,476 / 8 recorded (41 sessions incl.
  zero-token probes). All free-tier: $0 spend; the binding constraint was
  the 1,000/day free request ceiling, hit during benching on 21 Dec.
- Records: each seat appends its own `lookback/<seat>.md`; completed work
  is cited by git revision hash + room message ID in every verdict/packet.
- Platform issues (throttling bans, restart-uncleared queues, reseed
  loops, reasoning-time gate) reported to Daniel Gal (BAND) on LinkedIn,
  21–22 Dec; escalated to BAND engineering.
