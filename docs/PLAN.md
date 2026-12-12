# Plan / to-do — Dark Factory entry

## Phase 0.5 — BAND before everything (gate for all later phases)

- [x] Deep dive into BAND: offers + limitations documented in `docs/BAND.md`
      (mention routing/context loss, no orchestration, BAND executes nothing,
      one process per key, key rotation lag, Free 2-week retention, cloud data
      flow, version churn, path-dependent HITL).
- [x] `AGENTS.md`: mandatory read order — `docs/BAND.md` first, before any
      stack or documentation planning; then SCOPE → QUALITY-GATES → PLAN.
- [x] Governing principle recorded: first-principles/minimal stack (stdlib
      everywhere; BAND Python SDK the sole allowed external dependency, at the
      seat boundary only; exceptions declared in `FACTORY.md`).
- [x] All later phases re-checked against `docs/BAND.md` limitations
      (handoff full-context contract, one process per seat key, early room
      export, conversational adapters cannot edit/run — seats need tool access).

Decisions taken (12 Dec 2026):

- **BAND wiring:** Python SDK seats (`band-sdk[langgraph]`) in-repo —
  planner / builder / checker (+ scripted driver for rehearsals).
- **Models:** one OpenAI-compatible adapter switched purely by environment
  (`MODEL_BASE_URL`, `MODEL_NAME`, `MODEL_API_KEY`). Open-weight via API is
  the target; local (Ollama/vLLM) must work by changing env only.
- **Demo app:** invent a placeholder now to prove the pipeline end-to-end;
  it lives in `examples/demo-app/` and is expected to be replaced by the real
  submitted app once the secret task is known. Mandates must never reference it.
- **Quality gates:** the factory's checker seat runs the three existing
  quality gates (see `docs/QUALITY-GATES.md`) — they are the automation's
  acceptance mechanism, not an afterthought.

## Phase 0 — Repo & documentation

- [x] Clone `1stBaseFoundation/Highland-Park-AI-Motive` (was empty) into the
      working directory.
- [x] `README.md`, `.gitignore` (secrets first: `agent_config.yaml`, `.env*`).
- [x] `docs/SCOPE.md` — hackathon scope (challenge, scoring, submission,
      disqualifiers, dates).
- [x] `docs/PLAN.md` (this file) and `docs/QUALITY-GATES.md`.
- [x] Initial commit + push.

## Phase 1 — Mandates & genericity gate (before kick-off)

- [x] `mandates/planner.md`, `mandates/builder.md`, `mandates/checker.md` —
      generic standing instructions with exactly these sections:
      `## Owns`, `## Picks up work`, `## Passes work on`, `## Says no when`.
      No endpoint paths, field names, error codes, superlatives, project or
      task names — those belong in the job message.
- [x] Bake the quality gates into the mandates, esp. the checker's:
      checker re-runs tests + Gate 1/2 itself and reports **blocked** on any
      failure; builder fixes; planner does not hand off a stage whose gate is
      red (see `docs/QUALITY-GATES.md`).
- [x] `tools/check_mandate.py` — stdlib-only checker (missing sections,
      endpoint paths, HTTP status codes, code-formatted field names,
      superlatives; exit 1 on findings). Gate: 0 findings on all mandates.
- [x] `FACTORY.md` skeleton: seats, handoffs, models, gates, reuse statement.

## Phase 2 — BAND seats & demo rehearsal (before kick-off)

- [ ] Manual (account owner): BAND account at app.band.ai; create Planner /
      Builder / Checker (+ Driver) agents in the web app; create the room;
      copy IDs/keys into a local `agent_config.yaml` (gitignored) and the room
      ID from the URL. Keys are shown once — regenerate if lost.
- [x] `agents/seats.py` — scripted no-model seats first (per the official
      three-agent tutorial): mention-routed handoffs, wired before any model
      is added. `uv` venv, Python 3.11+.
- [x] `agents/check_connections.py` — every seat connects `running=True`;
      unknown seat name fails loudly (exit 1).
- [x] `agents/run_room.py` — one scripted job Driver → Planner → Builder →
      Checker → Driver, exit 0 only on the checker's pass.
- [x] Swap scripted replies for the env-switched model adapter (same room
      tools, same handoff protocol); keep scripted mode as the offline smoke.
      (Model seats are conversational; a coding runtime/tool wrapper is still
      required for live builder/checker execution — see Phase 3.)
- [ ] `examples/demo-app/` — invented placeholder service with a `Dockerfile`;
      builds and runs with no network (`docker build` + run `--network none`
      smoke test). Rehearsal only — not the submitted app.
      [Service, tests, and Dockerfile implemented; local smoke passed.
      Docker build unverified — Docker is not installed on this machine.]

## Phase 3 — Quality automation (the key to automation)

- [ ] Wire Gate 1 (static) + Gate 2 (regression, then diff coverage) into the
      checker's mandate as pass/fail commands with exit codes; **blocked**
      is a first-class result the planner must route on, not a comment.
      [Mandate/model-instruction wiring done; live execution needs the
      builder/checker coding runtime or tool wrapper.]
- [ ] Sonar syntax sweep on changed files (floating promises S6544,
      shadowed globals S2137, `Number.parseInt` S7773, strict equality,
      unused vars/imports) — zero new findings; no blanket suppressions.
      [Sweep commands documented; no JS/TS in the repo yet.]
- [ ] Gate 3 proof-log discipline for human-visible behaviour: instrument,
      hand off the exact expected lines + grep string, user confirms, logs
      removed only on user say-so, and the grep must be empty before commit.
- [ ] Factory-specific gates alongside the three: mandate checker clean,
      clean-container/offline start, secrets never in git (`.gitignore` +
      pre-push scan of the public repo).

## Phase 4 — Task week (14–21 Dec)

- [ ] On task reveal (~12 Dec) and kick-off (14 Dec 17:00 UTC): record stages,
      tests, scoring weights in `docs/` (task detail stays out of mandates).
- [ ] Confirm with organisers whether SDK-driven rooms satisfy the
      BAND Desktop requirement; if not, add Desktop seats sharing the same
      mandates before the submitted run.
- [ ] Paste the job into the room; run hands-off. No steering during the run.
- [ ] Produce the real app/service; stages → tests evidence in the room.
- [ ] Redacted room export → `room-export/`; ≤5 min video **with the room
      recording**; PDF presentation; final `FACTORY.md`.
- [ ] Pre-submit sweep: mandate checker 0 findings, offline container smoke,
      fresh-clone-without-BAND test, no secrets in history.
- [ ] Submit on Starfield Labs **before 21 Dec 17:00 UTC**.
      Manual steps: registration, BAND account/agents (Phase 2), recording,
      PDF, final submit click.

## Open risks / unknowns

- Secret task, stages, tests, weights unknown until reveal/kick-off — demo
  app may be discarded; keep it isolated in `examples/`.
- SDK seats vs BAND Desktop eligibility (see Phase 4 confirmation step).
- Keeping the submitted run hands-off: any mid-run human fix invalidates the
  "dark" claim — rehearsals exist to shake out steering needs beforehand.
