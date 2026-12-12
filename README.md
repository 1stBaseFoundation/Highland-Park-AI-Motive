# Highland Park AI Motive — Dark Factory

A multi-agent "dark factory" built for the
[Dark Factory Hackathon](https://starfieldlabs.ai/ai-hackathons/dark-factory-hackathon)
(Starfield Labs × BAND, 14–21 Dec 2026): at least three coding-agent seats
(planner, builder, checker) that plan, hand off, and check each other's work
through [BAND](https://www.band.ai/), and hand over a finished app with no
human steering during the submitted run.

Project name, task, and demo app are placeholders until the secret hackathon
task is revealed (~2 days before kick-off). The factory itself — generic seat
mandates, BAND wiring, and quality gates — is the durable artifact.

## Status

- [x] BAND deep dive (offers + limitations) — see [`docs/BAND.md`](docs/BAND.md);
      **agents: read this first** (see [`AGENTS.md`](AGENTS.md))
- [x] Scope documented — see [`docs/SCOPE.md`](docs/SCOPE.md)
- [x] Plan / to-do — see [`docs/PLAN.md`](docs/PLAN.md)
- [x] Quality gates for the agents — see [`docs/QUALITY-GATES.md`](docs/QUALITY-GATES.md)
- [x] Factory seats, mandates, and demo app implemented and tested offline —
      see [`FACTORY.md`](FACTORY.md); live BAND room rehearsal still needs the
      account owner's agents/room/keys (Phase 2 manual step)

## How it works

1. A **driver** (human or scripted seat) posts the job into a BAND room.
   Task-specific detail lives in that job message — never in the mandates.
2. The **planner** seat turns the job into ordered stages with a test per stage
   and hands each stage to the builder.
3. The **builder** seat implements the stage and hands it to the checker with
   the commands it ran as evidence.
4. The **checker** seat re-runs the tests and the quality gates itself
   (see `docs/QUALITY-GATES.md`); it does not trust the builder's summary.
   Failures go back to the builder/planner; a pass closes the stage.
5. The finished service must build and run from a clean container with no
   outbound network, and the BAND room recording is part of the submission.

Seats are wired with the BAND Python SDK (`band-sdk[langgraph]`, Python 3.11+)
and talk to a model through one OpenAI-compatible, environment-switched
adapter (`MODEL_BASE_URL`, `MODEL_NAME`, `MODEL_API_KEY`) — any model works,
open-weight via API is the focus, no GPU required. Scripted no-model seats
prove the wiring offline; see [`FACTORY.md`](FACTORY.md) for commands, the
handoff markers, and the current verification status.

## Repository layout

```
AGENTS.md    mandatory read order for agents (BAND.md first)
FACTORY.md   factory description for judges (seats, handoffs, gates, reuse)
docs/        BAND.md · SCOPE.md · PLAN.md · QUALITY-GATES.md
mandates/    planner.md · builder.md · checker.md   (generic, no task detail)
tools/       check_mandate.py                       (mandate genericity gate)
agents/      protocol.py · seats.py · check_connections.py · run_room.py
examples/    demo-app/ (rehearsal placeholder, not the submitted app)
room-export/ exported BAND room (redacted — no keys, ever)
pyproject.toml  pinned SDK (seat boundary) + dev test/coverage tools
agent_config.example.yaml  config template (real agent_config.yaml is gitignored)
```

## Secrets — never commit

`agent_config.yaml` (BAND agent IDs/API keys) and `.env` files are gitignored.
Configuration comes from environment variables only. A judge must be able to
clone this repo without a BAND account or any credential.

## Key dates (UTC)

- ~12 Dec 2026 — secret task revealed
- 14 Dec 17:00 — kick-off Q&A; stages, tests, scoring weights shared
- 21 Dec 17:00 — registration and submissions close

Full rules, scoring, prizes ($3,500 pool), and disqualifiers:
[`docs/SCOPE.md`](docs/SCOPE.md).
