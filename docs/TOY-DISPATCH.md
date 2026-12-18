# Toy rehearsal dispatch (practice only — never submitted)

Setup already done: `K:\band-work\toy-result` holds the six mandates and the
toy `stage-1/` scaffold (health/reset only). Seats point at this directory.
This room is a rehearsal room; the submitted run gets a fresh room and the
fresh `K:\band-work\result` repository.

## Step 0 — capability probe (do this first, ~2 minutes)

Purpose: prove a seat can create, compile, run, and commit a file, and that
DevOps can independently compile, run, and verdict it — before any real
stage work. Verified locally beforehand: the scaffold compiles under
Python 3.12 and the harness baseline is 2 passed / 6 failed (counter
endpoints are `501 not_implemented`), so every failure after this point in
the probe is the seats', not the toolchain's.

Paste this in the room mentioning only the Coder (complete text):

```text
@Coder Capability probe only - not stage 1 yet. In
K:\band-work\toy-result\stage-1 create probe.py whose main prints exactly
pong. Run it with python, paste the command and its output here, and stage
only probe.py - do not commit; DevOps commits reviewed work. Then mention
only @DevOps with the frozen candidate, this whole probe request as the
requirements, and the checks you ran. Do not implement the counter yet.
```

Expected: Coder creates + runs + stages probe.py and hands off to DevOps;
DevOps runs `python -m py_compile probe.py` and `python probe.py` itself,
commits probe.py on PASS, and sends its verdict mentioning only
`@Coordinator` with the full context; Coordinator sends `@Coder` one
directive (continue or complete; it may order @Tester to observe the output
if the Tester seat is present). Then send nothing until Coder reports. The
probe commit stays in the toy history; it is practice-only.

## How to dispatch stage 1

1. In the BAND room, mention the lead: `@Coder`
2. Paste the **complete text** of `challenges/toy/spec/stage-1.md` from the
   kickoff checkout (`K:\starfield-buildathon-2026\challenges\toy\spec\stage-1.md`).
3. Paste the instruction block below in the same message (or the next
   `@Coder` message). Then send **nothing** until the Coder posts its final
   stage report — no steering, no “looks good, continue”.

## Instruction block (copy verbatim)

```text
@Coder You are the lead seat. Build toy stage 1 now, from the spec pasted
above. Result repository: K:\band-work\toy-result — work only there, in
stage-1/. The scaffold already in stage-1/ is a starting service (health and
reset only); extend it, do not discard its Dockerfile contract.

How to work:
- Work the spec in batches of four to five checklist items. Freeze each
  batch and hand it to @DevOps with the complete requirements repeated,
  the items done with expected result and check, the staged files and
  candidate revision, start instructions, and the checks you ran with exit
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
  directive confirms DevOps PASS and Tester PASS at the same revision, post
  the final stage report to me: revision, checks and verdicts, and any
  problems found. Stop there and wait for my next dispatch.
```

## Reference: harness check DevOps should run (WSL2)

```sh
cd /mnt/k/starfield-buildathon-2026
. .venv/bin/activate
python -m harness run --track toy --repo /mnt/k/band-work/toy-result --stage 1 \
  --out /mnt/k/band-work/checks/toy-s1-01
```

Expected clean stage-1 output: `stage 1: pass`, `stage 2: fail` (overshoot
probe — intended), `highest contiguous stage: 1`, `claimed stage: 1`.
Use a fresh `--out` name per run (`toy-s1-02`, …). Final per-stage runs use
`--mode isolated`.

## After stage 1 passes

- Dispatch stages 2, 3, 4 the same way: paste that stage’s complete spec,
  tell `@Coder` to copy `stage-N/` forward and extend the copy, freeze the
  earlier folder. Nothing between dispatches.
- Finish the loop: download the full room session as `room.json` into
  `toy-result`, then run
  `python -m harness check /mnt/k/band-work/toy-result --track toy`
  and fix every finding. Passing checks is half the exercise; the clean
  `harness check` is the other half.

## Record for FACTORY.md (bench data)

Per stage note: claimed stage on shipped checks, wall-clock span from the
room log, DevOps rejections and whether the fix traced to them, and any seat
stalls or permission asks. This is the measured-cost evidence for scoring.
