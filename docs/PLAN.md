# Plan / progress — Dark Factory entry (Exposure track)

Last updated: 20 Dec 2026. Authoritative sources:
`docs/BAND.md`, `docs/SCOPE.md`, `docs/QUALITY-GATES.md`, and the official
kickoff kit (`band-ai/starfield-buildathon-2026`, participant guide).

## Settled at kick-off (supersedes earlier open questions)

- **Task: Exposure** — backend tracking fleet software, advisory exposure,
  and the daily patch plan. Four stages, all released at kick-off; work in
  order, folder per stage, each folder cumulative and standalone.
- **Seats run in BAND Desktop** — at least three distinct coding-agent seats
  configured in Desktop (gate 1). The in-repo Python SDK seats are legacy
  offline rehearsal only and cannot be the submitted seats.
- **Scoring:** Factory 25% · Exposure score 30% · Agent Teamwork 25% ·
  App 20%. Tie-break: faster delivery from the room log.
- **Disqualifiers:** hand-built code (code must come from the Desktop room),
  code written to the shipped tests, mandates naming track detail.
- **Deadline:** Mon 21 Dec 2026, 18:00 CET. Video must show the room working.

## Factory design (locked 14–15 Dec 2026)

Five BAND Desktop seats, all on the OpenCode runtime, free OpenRouter models
(1,000 requests/day account). Mandates in `mandates/` (genericity checker:
0 findings). Every mandate carries the full responsibility matrix, quoted
seat handles, and closure discipline (terminal status messages, duplicate
suppression). Consultants each keep a write-exclusive, append-only
`lookback/<seat>.md` history (document-before-sharing; Coder read-only) as
the dispute record.

| Seat | Model | Owns |
|---|---|---|
| Coder (lead) | `openrouter/nvidia/nemotron-3.5-super-vl:free` | Stage outcome, integration, decisions, implementation, final report; works in batches of 4–5 and hands only to DevOps |
| Coordinator | `openrouter/nvidia/nemotron-3.5-super-vl:free` | Stage closure gate (packet with both PASSes at one revision → CLOSED confirm), checklist/activity records, hourly-tick chases (one chase, then a recorded blocker) |
| Accountant | `openrouter/nvidia/nemotron-3.5-lightning:free` | Fork costing: request/time, blast radius, reversibility, single-responsibility fit, bench evidence, Exa web research for external facts (bounded backoff 30s/120s/300s); Coder side-channel only |
| DevOps | `openrouter/nvidia/nemotron-3.5-lightning:free` | Verification: quality gates (static, tests it writes, isolated sandbox, harness verdicts, artifact launch), cleanup, refactors, 300-line limit, modularity, final committed state; BLOCKED to Coder, PASS forwarded to Tester |
| Tester | `openrouter/nvidia/nemotron-3.5-super-vl:free` | Validation: black-box UI/API acceptance on a DevOps PASS forward, edge/boundary and stated non-functional checks, findings with severity, scope-gap reports, defect retests; verdict to Coder only |

Decision rules: flattened one-way ring — Coder batch handoff → DevOps
verdict (BLOCKED to Coder, PASS forwarded to Tester) → Tester verdict →
Coder. Coder sends Coordinator one closure packet per stage (both literal
PASSes at one revision); Coordinator confirms CLOSED or returns a revisit.
Status claims are not work; Accountant consult is a Coder
side-channel. Coder owns the tick: an operator-scheduled routine wakes
it to compare outbound handoffs against verdicts received, send one
chase to a quiet seat (no new work), or settle silently when nothing is
owed. Coder follows consultant
recommendations by default or records a reason in-room. DevOps verdicts are
binary (no deferred or build-level pass), and a stage closes only on DevOps
PASS plus Tester PASS at the same revision, confirmed by Coordinator CLOSED.
In the submitted run no seat asks the human anything after dispatch.

## Progress

### Done

- [x] Repo, scope/plan/gates docs, BAND deep dive as mandatory first read.
- [x] Five generic mandates recorded (`coordinator`, `accountant`, `devops`,
      `coder`, `tester`) with Harness/Model/Effort headers, quoted seat
      handles, responsibility matrix, lookback and closure-discipline
      sections; `tools/check_mandate.py` reports 0 findings. Ring serialized
      (18 Dec): Coder batch → DevOps → Coordinator → Tester → Coordinator
      directive → Coder. Trimmed to under 800 words each on 20 Dec; Timekeeper
      retired (Coordinator owns activity record and tick chases).
- [x] Quality gates adapted into the DevOps mandate
      (`docs/QUALITY-GATES.md` remains the dev-side reference).
- [x] OpenCode 1.19.6 installed; OpenRouter provider connected; model
      selection verified live in the TUI (Nemotron 3 Ultra free responding).
- [x] BAND Desktop test room created; a seat replied to an `@handle` message.
- [x] Docker Compose + setup doc added (`docker-compose.yaml`, `docs/DOCKER.md`);
      demo service container definition already present and network-free.
- [x] Docker Desktop installed and running (daemon verified); compose smoke
      passed (`/health` OK), then torn down.
- [x] Kickoff kit cloned at `K:\starfield-buildathon-2026`; harness env built
      in WSL2 Ubuntu (Python 3.12 venv, requirements, Playwright Chromium);
      `harness check` on the skeleton result repo reports only the expected
      missing FACTORY.md / stage-1 / room.json.
- [x] Tester tooling verified on Windows host (18–19 Dec): Python 3.12.6,
      Playwright 1.59.0, headless Chromium launch OK; no MCP browser server
      attached (evaluated, declined — shared config + scripted evidence);
      documented in `docs/TESTER.md` and the `FACTORY.md` reuse statement.
      Tester Desktop seat created by the operator (Super VL, medium effort).
- [x] Result repository prepared at `K:\band-work\result` (init commit with
      mandates, secrets-first `.gitignore`, README skeleton); `K:\band-work\checks`
      created for harness outputs.
- [x] Five BAND Desktop seats created (OpenCode, explicit models, toy-result
      working directory for rehearsal), `@handle` exchanges verified;
      capability probe passed (Coder create/compile/run/commit, DevOps
      independent PASS verdict).
- [x] Probe 2 passed after fixes: lookback dispute resolution, Exa-backed
      Accountant costing with citations, loop-breaker closure discipline
      (mutual closure ping-pong eliminated), bounded tick-evidence gathering.
- [x] All three repos pushed: dev, private toy rehearsal, public submission
      (`Highland-Park-AI-Motive-Submission`).

### Blocked / next, in order
- [ ] Gate-hardening bench round (19 Dec): toy stage 1 was dispatched on the
      ring mandates but produced ring violations — Coordinator closed on
      DevOps PASS alone ("Tester verdict N/A … effectively pass"), DevOps
      replied to Coder directly and accepted SHA-256 hashes as a revision in
      a non-git working copy, Coordinator messaged DevOps, and the PORT
      default spec line (8080) was delivered as 8088 and PASSed anyway.
      Tester never woke: no message ever mentioned `@Tester`, and jamd shows
      only coder/devops/coordinator waking. Hardening applied to all
      mandates: mandatory test order after any DevOps PASS with observable
      criteria (final batch always ordered), literal Tester PASS required for
      closure ("N/A / effectively pass" forbidden), no DevOps→Coder messages
      at all, DevOps git-init baseline + BLOCKED on hash-only candidates,
      literal-wording requirement checks including defaults, Coder working-
      copy confinement. Next bench: toy stage 2 in `K:\band-work\1st-build`
      (result dir + port default 8088 per operator), pre-dispatch checklist
      in `docs/TOY-DISPATCH.md` (handle exchange, confirm Tester wakes before
      dispatch).
- [ ] Round-2 bench (19 Dec, dirty 1st-build): the hardened ring gates worked
      for the core loop — Tester woke, was ordered, returned a literal PASS
      at `e9f1b23`, raised scope gap T-SCOPE-1 (RUN.md 204 vs Content-Type),
      Coordinator resolved it in lookback, closure directive quoted both
      verdicts at the same revision. But: leftover first-try files were
      committed as baseline so the round validated stale output; `git init`
      landed in `stage-1/.git` (working-copy root never a repo, nested
      repo, lookback committed inside stage folder); a post-closure commit
      `5b3e2fa` drifted the cited revision; DevOps/Coordinator ran a ~20-msg
      "confirmed standing down" acknowledgement loop with Coder posting
      `[silence — end turn]` to @DevOps and a Coder→Coordinator status note.
      Fixes applied: 1st-build wiped clean (no archive); all mandates
      get stricter closure discipline (standing-down/acknowledgement never
      sent and never answered; end turn with no outgoing message/tool call;
      no `[silence]` placeholders; Coder silent after final report);
      DevOps git-init only at working-copy root, nested `.git` or toplevel
      in a stage folder = BLOCKED; closed revision frozen (no post-verdict
      commit for that stage); stage folders hold only the spec's deliverable
      (tests/caches/notes/evidence/lookback outside, at working-copy root);
      Coder writes only deliverable into stage folder and never runs
      `git init`. Next: fresh toy stage 1 dispatch in clean `1st-build`
      (`docs/TOY-DISPATCH.md`), default port 8088 per operator.
- [ ] Round-2b bench (20 Dec, clean `1st-build`): Coder woke on the dispatch,
      built `stage-1` locally and posted the batch handoff to `@DevOps` at
      09:55. The ring stalled at DevOps: `nemotron-3-ultra-550b-a55b:free`
      returned upstream 400 (`NVIDIA: DEGRADED function cannot be invoked`)
      on Coordinator and DevOps turns, so the seats woke and died silently.
      Swapped Coordinator/Accountant/DevOps to
      `openrouter/prime-intellect/intellect-4:free` (probe: 1/7 OK, 6/7
      upstream 429 — retry-sensitive). Mandates restructured the same day
      for role clarity and to remove contradictions: Coder hands a staged
      candidate and DevOps owns baseline/commit/revision; drift check scoped
      to stage-folder files (lookback or evidence commits are not drift);
      NOT-TESTABLE is a defined Tester verdict the Coordinator handles;
      context requests are an explicit Coordinator message; every seat's
      closure target is its own; batch floor has a final-batch exception;
      stalled handoffs are handled by Coordinator chases (one chase, then a
      recorded blocker) and Coder carries the blocked item; provider-failure
      retry rule stays Accountant-only for now.
- [ ] Rate-limit workaround (20 Dec): BAND exposes no per-agent rate limit or
      tool-call pause, and its ACP client abandons a turn on OpenCode's
      `provider.rate-limit` (429) error. Added local OpenCode plugin
      `tools/plugins/rate-limit-guard.ts` (synced to
      `.opencode/plugins/` in every working copy): per-session 3–4 s pacing
      between model requests, retry hook with 3 s exponential backoff capped
      at 60 s honouring `retryAfterMs`, and an `http.response` guard that
      re-issues 429/5xx responses up to 8 times. Verified against a local mock
      OpenAI endpoint: 4 consecutive 429s recovered (3 s then 6 s retries),
      and a tool-call round trip spaced the two model requests 3.03 s apart.
      `opencode plugin list` in `1st-build` shows `rate-limit-guard`.
- [ ] Five-seat lean ring (20 Dec): Timekeeper retired — Coordinator owns the
      activity record and the hourly tick (one bounded check, one chase to a
      quiet seat, then a recorded blocker). All five mandates trimmed under
      800 words and de-duplicated; Coordinator loop gates made explicit for
      DevOps BLOCKED, non-observable items, Tester FAIL/SCOPE GAP/NOT-TESTABLE.
      `tools/sync_mandates.py` now prunes stale mandates and plugins from
      working copies. Operator: disable the old `timekeeper-tick` routine,
      create a 60-minute routine mentioning only `@Coordinator`, remove
      `@Timekeeper` from the room, restart the five seats.
- [ ] Toy stages 1–4 in a fresh room with final mandates pasted into seat
      Instructions: DevOps runs harness checks per stage, revision posted in
      room, `room.json` downloaded, `harness check` clean. Record bench
      metrics (claimed stage, wall time, requests per seat, catches) for
      the submission `FACTORY.md`.
- [ ] Submitted run: fresh room (result repo already prepared/pushed,
      seat memory empty), seat working directories switched to
      `K:\band-work\result`, hourly Coordinator tick routine enabled before
      dispatch and disabled after the final report. Dispatch per stage with the complete spec;
      open each spec only at its stage; freeze each folder once the next
      spec opens; final isolated (`--mode isolated`) harness run per stage
      by DevOps.
- [ ] Submission: `harness check` from a fresh clone, `harness run --all
      --mode isolated`, follow each `RUN.md`, download full-session
      `room.json` unchanged (scan for credentials first), complete
      `README.md` + `FACTORY.md` (design, measured costs/time, failure
      handling — OpenCode usage reported manually, `harness usage` covers
      Claude/Codex logs only), record video showing the room, presentation
      PDF, submit before 21 Dec 18:00 CET.

## Scope fit check (15 Dec 2026)

Prize pool verified against `docs/SCOPE.md`: BAND $750/$500/$250 plus
Starfield $1,000/$600/$400 = $3,500 total. Rubric mapping:

| Criterion | Weight | Our evidence / gap |
|---|---|---|
| Factory | 25% | Generic mandates (checker 0, quoted handles, no track vocab); reusable via submission `FACTORY.md` (still to complete) incl. measured costs/time from lookbacks + Coordinator activity records; catches/recovery shown in toy (501 baseline → claimed stages, loop-breaker fix) |
| Exposure score | 30% | Held quarters per stage folder; stages 3–4 = 70% of this criterion. Gap: no stage built yet; sample-quarter tuning belongs in toy/practice, never by writing to shipped tests |
| Agent Teamwork | 25% | Distributed work across 5 seats, serialized one-way ring with gated handoffs, DevOps rejections change code, lookback disputes quoted, unbroken git history, no steering after dispatch. Gap: delivery-time span starts at submitted room creation — create it only when ready to dispatch stage 1 |
| App | 20% | Stage-2 dashboard states + maintainable code (DevOps 300-line/SRP gates). Gap: no service exists until toy/submitted runs |

Gates: (1) five Desktop seat identities (all five created) + named
mandates with Harness/Model lines; (2) reciprocal
`@handle` exchange in submitted room log — must occur in the fresh submitted
room; (3) `stage-1/` clean-
container start via `RUN.md` — pending first build; (4) generic mandates +
spec-built code — checker clean, dispatch discipline holds the line.

## Risks

- Free-model behaviour at task scale is still only probe-proven (Ultra turns
  observed at 6–7 minutes; a silent tick once cost 32 tool calls, now bounded
  to one check per tick). The toy stages decide whether
  mandates or scope need adjustment before the submitted run.
- Hourly tick latency: a provider-dead seat is detected within ~1 hour by
  design; acceptable, but a stage that stalls repeatedly may justify
  30-minute ticks.
- Stage discipline is scored: overshoot folder, editing a frozen folder, or
  opening a later spec early all cost Factory/Teamwork points (guide rules).
- Room log is public evidence: no steering mid-run, no secrets, no history
  rewriting (no amend/rebase/squash of band commits).
