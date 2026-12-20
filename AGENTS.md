# Agent instructions — Highland Park AI Motive (Dark Factory)

## Read order (mandatory, before planning or writing anything)

1. **`docs/BAND.md`** — what BAND offers and its limitations. This comes
   **first**: BAND's mechanics (mention routing, context limits, retention,
   key handling) decide what the factory can do. No stack or documentation
   planning before this file.
2. **`docs/SCOPE.md`** — hackathon rules, scoring, submission, disqualifiers.
3. **`docs/QUALITY-GATES.md`** — the three gates every change must pass;
   a red gate means **blocked**, reported honestly, never hidden.
4. **`docs/PLAN.md`** — current decisions and phase to-dos.

## Governing principles

- **First principles, minimal stack.** App service and factory tooling are
  built on the Python standard library. The BAND Python SDK is the single
  allowed external dependency, at the seat boundary only (see `docs/BAND.md`).
  Any other dependency needs a stated reason and a declaration in
  `FACTORY.md`'s reuse statement.
- **Mandates stay generic.** No task detail (endpoints, field names, error
  codes, project/task names) in `mandates/` — task detail lives in the job
  posted to the BAND room. Run `tools/check_mandate.py` before committing.
  Edit mandates only in this repository; working copies are synced with
  `python tools/sync_mandates.py` and verified with `--check` before a run.
  Never edit a copied mandate in a working copy.
- **Handoffs carry full context.** A BAND recipient only sees messages that
  mention it; never rely on shared room history reaching a seat.
- **Secrets never enter git or a room.** `agent_config.yaml` and `.env*` are
  gitignored; config comes from environment variables only.
- **Submitted service runs offline.** It must build and start from a clean
  container with no outbound network.
- **Commits:** never attribute a commit to a model/vendor/tool — no
  `Co-Authored-By` naming an AI. When a trailer is wanted, credit
  `Matthew Franklin Tong <138101304+MinusMedley@users.noreply.github.com>`.
  Never use `git commit --no-verify`; fix the message instead.
