# Highland Park AI Motive — Dark Factory

A six-seat BAND Desktop dark factory built for the
[Starfield Labs × BAND Dark Factory Hackathon](https://starfieldlabs.ai/ai-hackathons/dark-factory-hackathon)
(14–21 Dec 2026). The band — **Coder** (lead implementer), **Coordinator**
(planning/progress/sign-off gate), **Accountant** (costing + web research),
**DevOps** (verification/tests), **Tester** (validation/UI+API acceptance),
and **Timekeeper** (activity watchdog) — plans, hands
off, and independently checks its own work in a BAND room, then builds the
**Exposure** service (fleet software vs security advisories, daily patch
plan) with no human steering during the submitted run.

All seats run the OpenCode runtime in BAND Desktop on free OpenRouter
Nemotron 3.5 Super VL for Coder/Tester, Nemotron 3.5 Lightning for Timekeeper,
Intellect 4 for Coordinator/Accountant/DevOps after the Ultra free endpoint
went degraded on 20 Dec). Every mandate is generic — task detail lives only in
the dispatched spec — and every seat carries the full responsibility matrix
plus a write-exclusive, append-only lookback history as the dispute record.

## Repositories

| Repo | What it is |
|---|---|
| [Highland-Park-AI-Motive](https://github.com/1stBaseFoundation/Highland-Park-AI-Motive) | This dev repo: factory design, mandates master copies, docs, offline tests |
| [Highland-Park-AI-Motive-Submission](https://github.com/1stBaseFoundation/Highland-Park-AI-Motive-Submission) | **The submitted repo** (public): mandates, room log, `stage-1/`…`stage-4/` built by the band |
| [Highland-Park-AI-Motive-Toy](https://github.com/1stBaseFoundation/Highland-Park-AI-Motive-Toy) | Private unscored toy rehearsal repo |

## Status (15 Dec 2026)

- [x] BAND mechanics documented (`docs/BAND.md` — read first, see `AGENTS.md`)
- [x] Scope, scoring, gates, kick-off facts (`docs/SCOPE.md`, `docs/PLAN.md`)
- [x] Five generic mandates + responsibility matrix + lookback system;
      genericity checker at 0 findings
- [x] Docker running; event harness environment built (WSL2); compose smoke OK
- [x] Five Desktop seats created and probed: capability probe, dispute
      resolution, Exa-backed costing, silent ticks, loop-breaker closure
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
2. Work runs one-way in a serialized ring: **Coder** hands batches of 4–5
   checklist items to **DevOps** (static/unit/isolated harness/artifact
   launch verification + commit); DevOps verdicts to **Coordinator**;
   Coordinator orders **Tester** when the items-so-far can be observed and
   waits for its black-box UI/API acceptance verdict; Coordinator then sends
   Coder one continue or revisit directive. **Accountant** prices genuine
   forks on a Coder side-channel; **Timekeeper** (hourly local routine tick)
   chases stalled handoffs outside the ring.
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

## Repository layout (this repo)

```
AGENTS.md    mandatory read order for agents (BAND.md first)
FACTORY.md   factory description (seats, handoffs, gates, reuse, costs)
docs/        BAND.md · SCOPE.md · PLAN.md · QUALITY-GATES.md · DOCKER.md · TESTER.md · TOY-DISPATCH.md · TIMEKEEPER-ROUTINE.md
mandates/    coordinator · accountant · devops · coder · tester · timekeeper (generic, task detail excluded)
tools/       check_mandate.py (mandate genericity gate) · sync_mandates.py (mandate copy/verify gate)
agents/      legacy SDK rehearsal seats (offline only; submitted seats are Desktop-owned)
examples/    demo-app/ (rehearsal placeholder, not the submitted app)
docker-compose.yaml  local demo smoke stack (see docs/DOCKER.md)
pyproject.toml       pinned SDK (seat boundary) + dev test/coverage tools
```

## Secrets — never commit

`agent_config.yaml`, `.env*`, and provider keys are gitignored/local only.
A judge must be able to clone the submission repo without a BAND account
or any credential.
