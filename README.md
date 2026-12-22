# Highland Park AI Motive — Dark Factory

A five-seat BAND Desktop dark factory built for the
[Starfield Labs × BAND Dark Factory Hackathon](https://starfieldlabs.ai/ai-hackathons/dark-factory-hackathon)
(14–21 Dec 2026). The band — **Coder** (lead implementer), **Coordinator**
(planning/progress/sign-off gate and activity owner), **Accountant**
(costing + web research), **DevOps** (verification/tests), and **Tester**
(validation/UI+API acceptance) — plans, hands
off, and independently checks its own work in a BAND room, then builds the
**Exposure** service (fleet software vs security advisories, daily patch
plan) with no human steering during the submitted run.

All seats run the OpenCode runtime in BAND Desktop on free OpenRouter models
(Nemotron 3.5 Super VL for Coder/Tester/Coordinator, Nemotron 3.5 Lightning for
Accountant/DevOps; both free families after the Ultra and
Intellect-4 free endpoints degraded around 20–21 Dec). Every mandate is generic — task detail lives only in
the dispatched spec — and every seat carries the full responsibility matrix
plus a write-exclusive, append-only lookback history as the dispute record.

## Repositories

| Repo | What it is |
|---|---|
| [Highland-Park-AI-Motive](https://github.com/1stBaseFoundation/Highland-Park-AI-Motive) | This dev repo: factory design, mandates master copies, docs, offline tests |
| [Highland-Park-AI-Motive-Submission](https://github.com/1stBaseFoundation/Highland-Park-AI-Motive-Submission) | **The submitted repo** (public): mandates, room log, `stage-1/`…`stage-4/` built by the band |
| [Highland-Park-AI-Motive-Toy](https://github.com/1stBaseFoundation/Highland-Park-AI-Motive-Toy) | Private unscored toy rehearsal repo |

## Status (20 Dec 2026)

- [x] BAND mechanics documented (`docs/BAND.md` — read first, see `AGENTS.md`)
- [x] Scope, scoring, gates, kick-off facts (`docs/SCOPE.md`, `docs/PLAN.md`)
- [x] Five generic mandates (each under 800 words) + responsibility matrix +
      lookback system; genericity checker at 0 findings
- [x] Docker running; event harness environment built (WSL2); compose smoke OK
- [x] Five Desktop seats created and probed: capability probe, dispute
      resolution, Exa-backed costing, loop-breaker closure
- [x] Rate-limit guard plugin (`tools/plugins/rate-limit-guard.ts`) synced to
      every working copy: per-session 3–4 s pacing, retry backoff, HTTP 429
      guard
- [x] Timekeeper retired: Coordinator owns the activity record and the hourly
      tick chase (one chase, then a recorded blocker)
- [ ] Toy stages 1–4 rehearsal and `harness check` clean on the toy repo
- [ ] Submitted run: fresh room, Exposure stages dispatched in order
- [ ] Submission package: `room.json`, `usage.json`, video, presentation
      before **21 Dec 18:00 CET**

Scoring: Factory 25% · Exposure score 30% · Agent Teamwork 25% · App 20%.
Prizes: $3,500 pool (BAND $750/$500/$250; Starfield $1,000/$600/$400).
Full detail in [`docs/SCOPE.md`](docs/SCOPE.md).

## How it works

1. The driver dispatches one stage spec into the room, mentioning only the
   **Coder** (lead). Nothing goes to the band between dispatches.
2. Work runs one-way in a flattened ring: **Coder** hands batches of 4–5
   checklist items to **DevOps** (static/unit/isolated harness/artifact
   launch verification + commit); DevOps returns BLOCKED to Coder or
   forwards its PASS to **Tester** for black-box UI/API acceptance; Tester
   verdicts to Coder. Coder sends **Coordinator** one closure packet per
   stage (both PASSes at one revision); Coordinator confirms CLOSED or
   returns a revisit. **Accountant** prices genuine
   forks on a Coder side-channel. Coder also owns the tick: an
   operator-scheduled local routine tick wakes it to compare outbound
   handoffs against verdicts received and send one chase to a quiet seat
   (carrying no new work), or settle silently when nothing is owed.
3. Each stage folder is a complete clean-container service (`Dockerfile` +
   `RUN.md`), claimed only when its cumulative harness suites pass — and
   frozen once the next spec opens.

Offline, without BAND: mandate checker, SDK rehearsal seats, and the demo
service run locally (`python tools/check_mandate.py mandates/`,
`.venv\Scripts\python.exe -m pytest -q`). The Tester seat drives the running
service with host-installed **Playwright** (headless Chromium) and Python
stdlib HTTP — a factory-host tool like Docker, never shipped in a stage
folder or image; no MCP browser server is attached. See
[`docs/TESTER.md`](docs/TESTER.md) and [`FACTORY.md`](FACTORY.md).

## Dependencies & reuse

- **Service**: Python standard library only; no pip dependencies, no
  outbound network at run time.
- **Factory host**: BAND Desktop + CLI (rooms, mention routing); OpenCode
  runtime for all five seats; Docker (isolated verification and the event
  harness); host-installed Playwright/Chromium for the Tester's UI checks
  only — never shipped in a stage folder or image, no MCP browser server.
- **Accountant research**: Exa MCP server (official documentation and
  release sources only, cited in lookback).
- **Local OpenCode plugins**: `rate-limit-guard` (429 pacing/retry) and
  `coordinator-guard` (tool-boundary seat limits), synced into every
  working copy by `tools/sync_mandates.py`.
- **Models**: free OpenRouter Nemotron 3.5 Super VL (Coder/Tester/
  Coordinator) and Lightning (Accountant/DevOps).
- **Reused by the factory**: the BAND Python SDK in the legacy offline
  rehearsal seats only (`agents/`); the submitted seats are Desktop-owned
  OpenCode. See the reuse statement in [`FACTORY.md`](FACTORY.md).

## Repository layout (this repo)

```
AGENTS.md    mandatory read order for agents (BAND.md first)
FACTORY.md   factory description (seats, handoffs, gates, reuse, costs)
docs/        BAND.md · SCOPE.md · PLAN.md · QUALITY-GATES.md · DOCKER.md · TESTER.md · TOY-DISPATCH.md
mandates/    coordinator · accountant · devops · coder · tester (generic, task detail excluded)
tools/       check_mandate.py (mandate genericity gate) · sync_mandates.py (mandate/plugin copy, verify, prune gate) · plugins/rate-limit-guard.ts · plugins/coordinator-guard.ts
agents/      legacy SDK rehearsal seats (offline only; submitted seats are Desktop-owned)
examples/    demo-app/ (rehearsal placeholder, not the submitted app)
docker-compose.yaml  local demo smoke stack (see docs/DOCKER.md)
pyproject.toml       pinned SDK (seat boundary) + dev test/coverage tools
```

## Secrets — never commit

`agent_config.yaml`, `.env*`, and provider keys are gitignored/local only.
A judge must be able to clone the submission repo without a BAND account
or any credential.
