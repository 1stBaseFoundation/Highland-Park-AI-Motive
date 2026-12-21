# Toy rehearsal runbook (operator only — never submitted)

**Audience: the person running the bench.** This is not the app specification
and judges never see it. It is the script you follow: what to paste into the
BAND room, in what order, and what to check afterwards.

**The app spec lives in the kickoff kit**, not in this repo:

- `K:\starfield-buildathon-2026\challenges\toy\spec\stage-1.md`
- `K:\starfield-buildathon-2026\challenges\toy\spec\stage-2.md`
- `K:\starfield-buildathon-2026\challenges\toy\spec\stage-3.md`
- `K:\starfield-buildathon-2026\challenges\toy\spec\stage-4.md`

A dispatch is two pastes into the room: the complete text of that stage's
spec file, then the instruction block below — both in an `@Coder` message (or
the block as the next `@Coder` message). Nothing else is pasted; the seats
read the spec from the room, never from a file path alone. The submitted run
uses the Exposure specs (`K:\starfield-buildathon-2026\challenges\exposure\spec\stage-1.md`
through `stage-4.md`) the same way.

Setup: `K:\band-work\1st-build` is the working copy for this bench, wiped
clean on 19 Dec — it contains only `mandates/`, this runbook, and the synced
`.opencode/plugins/rate-limit-guard.ts` (pacing 3–4 s between model requests,
retry backoff, HTTP 429 guard; copied by `tools/sync_mandates.py`). The
submitted run gets the fresh `K:\band-work\result` repository and a fresh
room. Seats' working directory points at `K:\band-work\1st-build`.

## Pre-dispatch checklist (every bench, before any `@Coder` dispatch)

1. Restart the five seats on the latest mandates (Tester included). Before
   dispatch, run `python tools/sync_mandates.py --check` from
   `K:\Highland Park AI-motive`: it must report `0 failed`. If it reports
   drift, a missing copy, or a `STALE` file, run
   `python tools/sync_mandates.py` and re-check. The sync also carries
   `tools/plugins/rate-limit-guard.ts` and `tools/plugins/coordinator-guard.ts`
   into `.opencode/plugins/` and prunes retired mandates; confirm
   `opencode plugin list` in the working copy shows both. After restarting
   the seats, the first Coordinator turn should leave a `detected` line in
   `.opencode/coordinator-guard.log`; if a Coordinator turn instead writes
   build files, the guard did not identify the session — stop and report.
2. Confirm the working copy is clean: no leftover `stage-N/`, `lookback/`,
   caches, or `.git` inside `1st-build` — DevOps initialises the repository
   at the working-copy root itself.
3. Confirm the Coordinator tick routine is enabled at the operator-set
   interval (posts a message mentioning only `@Coordinator`; idle-stop
   raised to 7200s on 21 Dec); disable it after the final stage report.
4. Paste the handle-exchange message mentioning all five seats:
   `@Coder @Coordinator @Accountant @DevOps @Tester Handles
   exchanged - rehearsal room. Mandates current. Ring one-way: Coder batch ->
   DevOps verdict (BLOCKED to Coder, PASS to Tester) -> Tester verdict ->
   Coder. Coordinator only on closure packet + tick. Mentions only when that
   seat must act. No steering after dispatch.`
5. Confirm **Tester wakes** (appears/reacts in the room log). If it does not,
   that is a seat failure: record it and do not dispatch through it.
6. Then dispatch. Send nothing after dispatch until the Coder posts its final
   stage report.

## How to dispatch stage 1

1. In the BAND room, mention the lead: `@Coder`
2. Paste the **complete text** of `challenges/toy/spec/stage-1.md` from the
   kickoff checkout (`K:\starfield-buildathon-2026\challenges\toy\spec\stage-1.md`),
   with the operator note that this bench's default port is **8088** (the
   spec's default line reads 8080; 8088 replaces it here uniformly).
3. Paste the instruction block below in the same message (or the next
   `@Coder` message). Then send **nothing** further.

## Instruction block (copy verbatim)

```text
@Coder You are the lead seat. Build toy stage 1 now, from the spec pasted
above. Working copy: K:\band-work\1st-build — every command runs inside it,
in full; do not write anywhere else. stage-1/ is empty: create the deliverable
from scratch (service source, Dockerfile, RUN.md) in stage-1/. That folder
holds only the deliverable the spec names — no tests, caches, notes,
evidence, lookback entries, or .git inside it. Do not run git init; DevOps
initialises the repository at the working-copy root. Bench override: the
listening port default is 8088, not 8080.

How to work:
- Work the spec in batches of four to five checklist items. Freeze each
  batch and hand it to @DevOps with the complete requirements repeated,
  the items done with expected result and check, the frozen candidate and
  changed files, start instructions, and the checks you ran with exit
  codes. @DevOps writes/runs the unit checks, runs the service prototype in
  an isolated container, runs the event harness itself, commits the reviewed
  batch on PASS, and sends its verdict to @Coordinator.
- Mention only @DevOps on a handoff. Do not message @Coordinator or @Tester
  directly and do not send status or completion claims. @Coordinator orders
  @Tester when the items done so far can be observed, waits for the verdict,
  and sends you one directive: continue with the next batch or revisit with
  the findings in full.
- Consult @Accountant only if a genuine fork appears (options differing in
  cost, scope, risk, or reversibility); its reply comes to you only.
  Otherwise proceed.
- If blocked or scope is unclear, record it as a blocked item in the batch
  handoff to @DevOps; the answer returns as a @Coordinator directive.
- Do not ask me for clarification, approval, or any decision. Resolve choices
  from the spec and within the ring. If you cannot proceed, record the
  blocker as the stage outcome.
- Stage 1 only. Do not open any later stage spec. When a @Coordinator
  directive confirms DevOps PASS and a literal Tester PASS at the same
  revision, post the final stage report to me: revision, checks and verdicts,
  and any problems found. A directive that closes without a literal Tester
  PASS is not a closure — record it as a blocked item instead. After the
  final report, post nothing further in the room; stay silent. Stop there and
  wait for my next dispatch.
```

## Reference: harness check DevOps should run (WSL2)

```sh
cd /mnt/k/starfield-buildathon-2026
. .venv/bin/activate
python -m harness run --track toy --repo /mnt/k/band-work/1st-build --stage 1 \
  --out /mnt/k/band-work/checks/toy-s1-01
```

Expected clean stage-1 output: `stage 1: pass`, `stage 2: fail` (overshoot
probe — intended), `highest contiguous stage: 1`, `claimed stage: 1`. Use a
fresh `--out` name per run (`toy-s1-02`, …). Final per-stage runs use
`--mode isolated`.

## Post-round checks (after the Coder final report)

- `git -C K:\band-work\1st-build rev-parse --show-toplevel` equals
  `K:/band-work/1st-build`; no `.git` inside `stage-1/`.
- No commit moved the closed stage's revision after the verdict `HEAD` it
  quoted; no seat cites a different hash for the closure.
- Tester was ordered and its verdict is quoted at the same revision as
  DevOps PASS; scope gaps resolved in `lookback/coordinator.md`.
- `stage-1/` holds only deliverable files (no tests, caches, notes, `.git`).
- No standing-down/acknowledgement ping-pong in the room log; terminals
  answered with silence (no `[silence]` placeholders).

## After stage 1 passes

- Dispatch stages 2, 3, 4 the same way: paste that stage's complete spec, tell
  `@Coder` to copy `stage-N/` forward and extend the copy, freeze the
  earlier folder. Nothing between dispatches.
- Finish the loop: download the full room session as `room.json` into
  `1st-build`, then run `python -m harness check /mnt/k/band-work/1st-build
  --track toy` and fix every finding. Passing checks is half the exercise;
  the clean `harness check` is the other half.

## Record for FACTORY.md (bench data)

Per stage note: claimed stage on shipped checks, wall-clock span from the
room log, DevOps rejections and whether the fix traced to them, and any seat
stalls or permission asks. Note separately whether Tester woke and was
ordered, whether the closure quoted a literal Tester PASS, whether any seat
sent traffic outside its ring edges, and whether any acknowledgement loop
occurred. This is the measured-cost evidence for scoring.
