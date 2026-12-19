# Toy rehearsal dispatch (practice only — never submitted)

Setup: `K:\band-work\1st-build` is the working copy for this bench (result
dir; port default 8088 per operator). The seats' working directory points
there. The submitted run gets the fresh `K:\band-work\result` repository and
a fresh room.

## Pre-dispatch checklist (every bench, before any `@Coder` dispatch)

1. Restart the six seats on the latest mandates (Tester included).
2. Paste the handle-exchange message mentioning all six seats:
   `@Coder @Coordinator @Accountant @DevOps @Tester @Timekeeper Handles
   exchanged - rehearsal room. Mandates current. Ring one-way: Coder batch ->
   DevOps verdict -> Coordinator test order -> Tester verdict -> Coordinator
   directive -> Coder. No steering after dispatch.`
3. Confirm **Tester wakes** (appears/reacts in the room log). If it does not,
   that is a seat failure: record it and do not dispatch through it.
4. Confirm every seat's working directory resolves to the named working
   copy. Then dispatch.

## How to dispatch stage 2

1. In the BAND room, mention the lead: `@Coder`
2. Paste the **complete text** of `challenges/toy/spec/stage-2.md` from the
   kickoff checkout (`K:\starfield-buildathon-2026\challenges\toy\spec\stage-2.md`).
3. Paste the instruction block below in the same message (or the next
   `@Coder` message). Then send **nothing** until the Coder posts its final
   stage report — no steering, no “looks good, continue”.

## Instruction block (copy verbatim)

```text
@Coder You are the lead seat. Build toy stage 2 now, from the spec pasted
above. Working copy: K:\band-work\1st-build — every command runs inside it,
in full; do not write anywhere else. Stage 1 is already delivered in
stage-1/; copy stage-1/ forward to stage-2/ and extend the copy. Freeze
stage-1/: no further changes there. The scaffold contract (Dockerfile build,
RUN.md no-manual-steps start) carries forward.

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
- Stage 2 only, plus stage 1 regression: stage 1 must still pass unchanged.
  Do not open any later stage spec. When a @Coordinator directive confirms
  DevOps PASS and a literal Tester PASS at the same revision, post the final
  stage report to me: revision, checks and verdicts, and any problems found.
  A directive that closes without a literal Tester PASS is not a closure —
  record it as a blocked item instead. Stop there and wait for my next
  dispatch.
```

## Reference: harness check DevOps should run (WSL2)

```sh
cd /mnt/k/starfield-buildathon-2026
. .venv/bin/activate
python -m harness run --track toy --repo /mnt/k/band-work/1st-build --stage 2 \
  --out /mnt/k/band-work/checks/toy-s2-01
```

Expected clean stage-2 output: stages 1 and 2 pass; `highest contiguous
stage: 2`; `claimed stage: 2`. Use a fresh `--out` name per run
(`toy-s2-02`, …). Final per-stage runs use `--mode isolated`.

## After stage 2 passes

- Dispatch stages 3, 4 the same way: paste that stage's complete spec, tell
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
ordered, whether the closure quoted a literal Tester PASS, and whether any
seat sent traffic outside its ring edges. This is the measured-cost evidence
for scoring.
