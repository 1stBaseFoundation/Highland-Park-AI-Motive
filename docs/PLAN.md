# Plan / progress — Dark Factory entry (Exposure track)

Last updated: 14 Dec 2026 (kick-off day). Authoritative sources:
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

## Factory design (locked 14 Dec 2026)

Four BAND Desktop seats, all on the OpenCode runtime, free OpenRouter models
(1,000 requests/day account). Mandates in `mandates/` (genericity checker:
0 findings). Every mandate carries the full responsibility matrix.

| Seat | Model | Owns |
|---|---|---|
| Coder (lead) | `openrouter/nvidia/nemotron-3.5-super-vl:free` | Stage outcome, integration, decisions, implementation, final report |
| Coordinator | `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` | Per-round exists-check, stage checklist, next steps, progress record |
| Accountant | `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` | Fork costing: request/time, blast radius, reversibility, single-responsibility fit, bench evidence on algorithmic paths |
| DevOps | `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` | Quality gates (static, tests it writes, isolated sandbox, harness verdicts), cleanup, refactors, 300-line file limit, modularity |

Decision rules: Coder follows consultant recommendations by default or
records a reason in-room. One consult round per question. DevOps PASS needs
the isolated harness run of the committed revision, never another seat’s
summary. In the submitted run no seat asks the human anything after dispatch.

## Progress

### Done

- [x] Repo, scope/plan/gates docs, BAND deep dive as mandatory first read.
- [x] Four generic mandates recorded (`coordinator`, `accountant`, `devops`,
      `coder`) with Harness/Model/Effort headers; `tools/check_mandate.py`
      reports 0 findings.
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
- [x] Result repository prepared at `K:\band-work\result` (init commit with
      mandates, secrets-first `.gitignore`, README skeleton); `K:\band-work\checks`
      created for harness outputs.

### Blocked / next, in order
- [ ] BAND Desktop: create/replace seats as Coordinator, Accountant, DevOps,
      Coder (OpenCode runtime, explicit per-seat model — never “follow
      default”, no OpenCode default model is configured), absolute
      result-repo working directory, permissions allowing edits/commands
      unattended, runtime check green, `@handle` ping-pong between seats.
- [ ] Fresh result repository (separate from this dev repo and the kickoff
      kit), git identity configured, empty at start.
- [ ] Toy rehearsal end-to-end with the final seats: reviewer-equivalent
      (DevOps) runs harness checks, revision posted in room, `room.json`
      downloaded, `harness check` clean. Record bench metrics (claimed
      stage, wall time, requests per seat, catches) for `FACTORY.md`.
- [ ] Submitted run: fresh room + fresh result repo, seat memory empty.
      Dispatch per stage with the complete spec; open each spec only at its
      stage; freeze each folder once the next spec opens; final isolated
      (`--mode isolated`) harness run per stage by DevOps.
- [ ] Submission: `harness check` from a fresh clone, `harness run --all
      --mode isolated`, follow each `RUN.md`, download full-session
      `room.json` unchanged (scan for credentials first), write `README.md`
      + `FACTORY.md` (design, measured costs/time, failure handling), record
      video showing the room, submit before 21 Dec 18:00 CET.

## Risks

- Docker absence blocks every container gate and harness run until fixed.
- Free-model behaviour is unproven at task scale; the toy bench decides
  whether mandates or scope need adjustment before the submitted run.
- Stage discipline is scored: overshoot folder, editing a frozen folder, or
  opening a later spec early all cost Factory/Teamwork points (guide rules).
- Room log is public evidence: no steering mid-run, no secrets, no history
  rewriting (no amend/rebase/squash of band commits).
