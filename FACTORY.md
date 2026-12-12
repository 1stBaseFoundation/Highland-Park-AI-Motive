# Factory — Highland Park AI Motive

A BAND-powered dark factory: a driver posts one job to a BAND room, three
standing seats plan, build, and check in stages, and the driver accepts only
when the checker's verdict is a pass. No human steering happens during a run.
Task detail lives in the job message posted to the room; mandates stay generic
and are checked by `tools/check_mandate.py`.

Read `docs/BAND.md` first. Its mechanics decide this design: recipients only
see messages that mention them, BAND executes nothing, and there is no
built-in orchestration — so every handoff repeats the full context its
recipient needs, and the protocol below lives in the mandates and seat code.

## Seats and handoffs

```mermaid
flowchart LR
    D[Driver / run_room.py] -->|FACTORY JOB| P[Planner seat]
    P -->|FACTORY STAGE| B[Builder seat]
    B -->|READY FOR CHECK| C[Checker seat]
    C -->|VERDICT: PASS or BLOCKED| P
    P -->|FACTORY COMPLETE or FACTORY BLOCKED| D
```

| Marker | From → to | Carries |
|---|---|---|
| `FACTORY JOB` | Driver → Planner | The whole job, posted once |
| `FACTORY STAGE` | Planner → Builder | Stage, expected result, check, scope, prior delivery, full job |
| `READY FOR CHECK` | Builder → Checker | Files changed, expected result, commands with exit codes, coverage, tests added, exceptions |
| `VERDICT: PASS / BLOCKED` | Checker → Planner | Commands the checker ran itself, exit codes, detail, next seat |
| `FACTORY COMPLETE / BLOCKED` | Planner → Driver | Terminal verdict for the run |

A blocked verdict is a first-class outcome: the planner re-plans or splits the
stage once, and reports a block to the driver if it comes back blocked again.
The driver exits 0 only on `FACTORY COMPLETE` with `VERDICT: PASS`.

The three standing mandates are `mandates/planner.md`, `mandates/builder.md`,
and `mandates/checker.md`, each with the four required sections. Run the
genericity gate before committing:

```powershell
python tools/check_mandate.py mandates/
```

## Seat runtimes

- **Scripted seats** (`agents/seats.py`, default mode) are deterministic
  no-model adapters that prove mention routing and handoff shapes end to end.
  They say plainly that no code changed and no project checks ran.
- **Model mode** (`--mode model`) uses the BAND `LangGraphAdapter` with one
  OpenAI-compatible chat model selected only by `MODEL_BASE_URL`,
  `MODEL_NAME`, and `MODEL_API_KEY`. Changing those three variables is the
  whole switch between an API-hosted open-weight model and a local
  Ollama/vLLM server — no code change.
- A conversational model adapter cannot edit files or run commands by itself.
  For a real coding run, the same mandates must be carried by a coding-agent
  runtime (BAND Desktop or a coding-agent adapter) or by seat code that wraps
  file-editing and command-running tools; the model instructions say to report
  **blocked** rather than claim a check ran when no execution tool exists.
  Confirm at kick-off whether SDK-driven rooms satisfy the event's BAND
  Desktop wording; the mandates are portable either way.

One process per seat key, always: a second WebSocket for the same agent
replaces the first.

## Quality gates in the factory

The gates in `docs/QUALITY-GATES.md` are the automation's acceptance
mechanism, not an afterthought:

- **Builder** writes code and tests in the same change, runs Gate 1 (static)
  and Gate 2 (tests) itself, and hands the checker the commands and exit
  codes as evidence.
- **Checker** independently re-runs Gate 1 and Gate 2 plus the Sonar syntax
  sweep; it never takes the builder's summary as evidence. Any failure is a
  **blocked** verdict naming the failing command.
- **Planner** carries verdicts in stage state and never hands off a stage
  with a red gate as done.
- Factory-specific gates alongside the three: mandate checker at 0 findings;
  the submitted service builds and starts from a clean container with no
  outbound network; no secrets in git.

## Running a rehearsal

Setup (once, by the account owner): create the Planner, Builder, Checker, and
Driver agents and one room at app.band.ai, then copy IDs/keys into a local
`agent_config.yaml` (gitignored; see `agent_config.example.yaml`) including
`room.room_id`. Keys are shown once — regenerate if lost, and restart the seat
process after rotating.

```powershell
# Check every seat connects (each must report running=True)
.venv\Scripts\python.exe -m agents.check_connections planner builder checker driver

# Run the three scripted seats in three terminals (one process per key)
.venv\Scripts\python.exe -m agents.seats planner
.venv\Scripts\python.exe -m agents.seats builder
.venv\Scripts\python.exe -m agents.seats checker

# Post one job and wait for the terminal verdict (exit 0 only on PASS)
.venv\Scripts\python.exe -m agents.run_room "Rehearse the wiring end to end."
```

Offline, without BAND: the full test suite and the demo service run locally.

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m examples.demo_app.service --port 8080
```

## Reuse statement

Per the manifest — build everything from first principles, avoiding
third-party repos and SDKs as much as possible:

- **BAND Python SDK** (`band-sdk[langgraph]==9.3.0`, pinned in
  `pyproject.toml`) is the single external runtime dependency, used only at
  the seat and driver boundary: room transport, mention routing, and the
  LangGraph model adapter. Room REST calls go through the SDK's generated
  client.
- Everything else is **Python standard library**: the demo/submitted service
  shape (`http.server`, `sqlite3`), the mandate checker, the handoff
  protocol, and the rehearsal driver logic.
- **Dev-only tools** (not shipped in the service): `pytest` and `coverage`
  for Gate 2, plus the `python:3.12-alpine` container base image for the
  demo Dockerfile. The service image installs nothing and needs no network.

## Status

- Mandates, genericity checker, scripted seats, connection checker, room
  driver, env-switched model adapter, and the rehearsal demo app are
  implemented and tested offline.
- Not yet exercised: a live BAND room (needs the owner's account, agents,
  room, and keys) and a Docker build (no Docker on the rehearsal machine;
  the Dockerfile installs nothing and the service was smoke-tested locally).
- The demo app in `examples/demo-app/` is a placeholder proving the pipeline;
  it is replaced by the real submitted service after the secret task reveal.
