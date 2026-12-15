# Dark Factory Hackathon — scope

Source: https://starfieldlabs.ai/ai-hackathons/dark-factory-hackathon
(Starfield Labs × BAND · Online · registered builders: 1,000+ at time of writing)

## The challenge

"Open models. Real code. One BAND of agents. Build a multi-agent system where
at least three agents plan, hand off and check each other's work through BAND.
Any model works, with a focus on open-weight ones, via an API or locally.
Teams of 1-6, fully online, free to join."

A *dark factory* is a team of coding agents that plans the work, builds it,
checks its own results, and hands over the finished product. The factory must
complete the task from start to finish with **no human steering along the way**
(experimentation while building is fine; the submitted run is hands-off).

- Every team gets the **same one task**. It is secret until ~2 days before
  kick-off. Exact stages, tests, and scoring weights are shared at kick-off.
- BAND is a **required technology** to be eligible for prizes: at least three
  coding-agent seats working together in BAND Desktop / a BAND room. Each seat
  has its own tools/model and its own **mandate file**; seats may share a
  runtime and a model. A seat may be any runtime BAND supports, including one
  built on the BAND SDK and run locally, on a cloud box, or in CI.
  *(Open question to confirm at kick-off Q&A: whether an SDK-driven room
  satisfies "in BAND Desktop", or Desktop seats are required for the run.)*

## Scoring — three things count

1. **Stages passed** — the task is made of stages, each with tests.
2. **App quality** — how well the finished app works.
3. **Agent collaboration** — how well the agents share and hand off work.

Weights are shared at kick-off.

## Models

All models allowed; open-weight is the focus. Use them through an API (no GPU,
no local setup) or run one locally. No big machine or big budget needed.

## What to submit

Submission form: team name, project name, description, PDF presentation, demo
video, public GitHub repo. The entry needs:

1. **Your band** — ≥3 separate coding-agent seats, each with its own mandate file.
2. **Generic mandates** — a mandate is a seat's standing instruction: what it
   owns, how it picks up and passes on work, and when it says no. It must be
   generic: no endpoint paths, field names, error codes, or anything tied to
   the task (task detail goes in the job pasted into the room). Test: *could
   another team building something completely different use your mandates as
   they are?*
3. **One public GitHub repository** a judge can clone without a BAND account:
   seat mandates, a `FACTORY.md` describing the factory, and the export of the
   BAND room the band worked in. Never commit API keys — env vars only.
4. **Video ≤ 5 minutes** including a recording of the BAND room that produced
   the solution, plus a walkthrough.
5. **Your service** must build and run from a clean container with **no
   outbound network**. Test this before submitting; a service that doesn't
   start scores zero.

## Disqualifiers (at a glance)

- A mandate that names task-specific detail.
- A video without the BAND room recording.
- A service that doesn't start from a clean container.

## Prizes — $3,500 pool

| Place | BAND | Starfield |
|------:|-----:|----------:|
| 1st   | $750 | $1,000    |
| 2nd   | $500 |   $600    |
| 3rd   | $250 |   $400    |

Submit a project → participation certificate; finalists/winners → achievement
certificate. Submissions must be original and MIT-compliant. Prize
distribution may take up to 90 days; rules/prizes may change at the
organiser's discretion.

## Rules & logistics

- Fully online, anywhere in the world. Anyone 18+; Starfield/BAND staff may
  join but cannot win prizes. Teams of 1–6.
- Design your band before kick-off; the submitted run starts at kick-off.
  Open-source libraries, models, and your own earlier tools are fine — say
  what you reused.
- Register on the event page (Google/GitHub/email sign-in).

## Key dates (UTC)

| When | What |
|---|---|
| ~2 days before kick-off | Secret task revealed |
| Mon 14 Dec 2026, 17:00 | Kick-off Q&A on Discord; stages/tests/weights shared |
| Mon 21 Dec 2026, 17:00 | Registration + submissions close (editing locks) |
| First week of Jan 2027 (est.) | Judging ends, winners announced |

## Setup & resources

BAND setup (before kick-off): free account at app.band.ai (no card) → download
BAND Desktop (macOS/Windows/Linux) → add CLI + coding-agent plugin, run
readiness checks → connect models, set up ≥3 seats.

- BAND docs: https://docs.band.ai/ · SDK quickstart:
  https://docs.band.ai/integrations/sdks/tutorials/setup
- Tutorial 01 — Connect three agents to one BAND room (planner/builder/checker
  handoff, scripted no-model seats first):
  https://starfieldlabs.ai/ai-tutorials/three-agents-band-room-hackathon
- Tutorial 02 — Write a mandate that works on your next project (4-section
  mandates + genericity checker):
  https://starfieldlabs.ai/ai-tutorials/write-agent-mandate-ai-hackathon-team
- BAND Hacker Guide: https://www.band.ai/hacker-guide
- Mentors/judges include Ofer Mendelevitch, Head of Developer Relations at BAND.

## Kick-off addendum (14 Dec 2026)

Source: `band-ai/starfield-buildathon-2026` participant guide (authoritative;
supersedes the open questions above).

- **Task: Exposure** — fleet software vs published advisories, daily patch
  plan under maintenance slots. Four cumulative stages, all released at
  kick-off; one complete folder per stage (`stage-1/` … `stage-4/`), each
  with its own `Dockerfile` + `RUN.md`. A folder claims its stage only if it
  passes ≥50% of every suite up to its number and does **not** pass the whole
  next suite. `stage-1/` must exist and start clean (entry gate).
- **Scoring:** Factory 25% · Exposure score 30% (held simulated quarters;
  stages 3–4 weigh 70% of it) · Agent Teamwork 25% · App 20%. Faster delivery
  (room-log span) breaks ties.
- **Seats in BAND Desktop are required** (≥3 distinct configured identities,
  mandate file per seat named after it, `Harness:`/`Model:` header lines).
  SDK-only seats do not satisfy eligibility. Gate 2 needs reciprocal
  `@handle` exchange between seats in the room log.
- **Disqualifiers:** hand-built code (submitted code must come from the room
  collaboration), code written to the shipped tests (3–9% of checks ship;
  build to the spec), mandates naming track detail (endpoints, fields, error
  codes — scanned against the track vocabulary).
- **Submitted repo layout:** `README.md`, `FACTORY.md`, `mandates/`,
  `room.json` (full-session download, unedited), `usage.json`, `stage-N/`
  folders. No nested `.git` inside stage folders; git history unrewritten.
- **Dates:** kick-off Q&A Mon 14 Dec 2026 18:00 CET; submissions close
  Mon 21 Dec 2026 18:00 CET (17:00 UTC).
