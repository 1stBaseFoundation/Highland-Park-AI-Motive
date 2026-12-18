# Quality gates for the agents

> NOTE (12 Dec 2026): add my existing quality gates to the agents — this is
> essentially the key to automation. The gates below are the standing gates
> for every change in this repo. In the factory they are not advice: the
> **checker seat runs them**, a red gate means the stage is **blocked**, and
> the planner routes on that verdict. A change is not done until all three
> gates pass; a failed or skipped gate is reported as **"blocked"** with the
> reason — never hidden.

## Gate 1 — Static (agent runs)

1. Run the package's `typecheck` and `lint` scripts when they exist
   (`npm run typecheck`, `npm run lint`); otherwise run directly:
   `npx tsc --noEmit` and `npx eslint . --max-warnings=0`. Exit code must be 0,
   warnings count as failure.
2. Python seats/app: the equivalent static pass (`py_compile` at minimum;
   `ruff`/`mypy` once configured) — exit 0, no warnings-as-noise.
3. Remove unused imports. No `any`, `@ts-ignore`, or `eslint-disable` without
   a one-line reason; every exception is listed as debt in the handoff.
4. Clear Sonar syntax findings in changed files (see "Syntax sweep" below).

## Gate 2 — Tests (agent runs; regression first, then diff coverage)

1. **Regression:** the full existing suite passes (`npm test` / `pytest`),
   not just the tests touched.
2. **New behaviour gets a test in the same change.** Coverage is measured on
   **changed files** (`git diff <base>...HEAD`, never repo-wide averages):
   business logic ≥ 90% lines and ≥ 90% branches; UI components ≥ 80%
   branches. Pure config/constants/types/barrels are exempt — state the
   exemption explicitly. Below threshold and can't fix → **blocked**.
3. Tests assert behaviour (status codes, return values, validation, error
   paths): no assertion-free tests, no mock-call-only tests, don't mock the
   module under test, no real database/network in unit tests.
4. If the package has no coverage command/config, say so in the handoff
   instead of inventing a global average.

## Gate 3 — Proof-log (agent instruments, user confirms)

1. Instrument entry point + each touched branch with a proof-log line whose
   prefix is `[G3` + `:scope]`, e.g. entry id / branch / auth fields after it
   (scope = short name, never the literal placeholder). Include decision
   data; **never** log tokens,
   passwords, or full request bodies.
2. Handoff states the exact expected lines in order, every log as `file:line`,
   and the grep string `git grep -n '[[]G3:'`.
3. The gate passes only when the **user confirms** they saw the lines.
   Un-triggerable paths are driven from a test with captured log shown.
4. Logs are removed only if the user says yes. **Before commit the grep must
   be empty** (stage new files first so it can see them); non-empty →
   stop, report blocked, do not commit.

## Syntax sweep (Sonar — companion to Gate 1)

Fix on sight, never silence (no `NOSONAR`/`eslint-disable`/`void`-promise
without a one-line reason at the exact line; blanket disables fail Gate 1):

- **Floating promises (S6544):** every promise is awaited, returned, or
  `.catch`-handled; fire-and-forget only with a stated reason. React
  handlers/effects/timeouts wrap async work the same way.
- **Shadowed globals (S2137):** never bind `Error`, `NaN`, `Infinity`,
  `undefined`, `eval`, `arguments`, `fetch`, `name`, `status`, `event`, …
- **Number namespacing (S7773):** `Number.parseInt(x, 10)`,
  `Number.parseFloat`, `Number.isNaN`, `Number.isFinite` — keep the radix.
- Also: strict equality (S1440), no unused locals/params/imports
  (S1481/S1128), no useless assignments (S1854), no empty blocks (S108),
  cognitive complexity (S3776), stable `key` props (S6479), no nested
  component definitions (S6478).

Sweep commands (changed files only — grep hits are candidates, confirm in
context, final count of new findings must be zero):

```bash
git grep -nP '^\s+[A-Za-z_$][\w$.]*\([^)]*\);\s*$' -- '*.js' '*.jsx' '*.ts' '*.tsx'
git grep -nP '\b(const|let|var|function)\s+(Error|NaN|Infinity|undefined|eval|arguments)\b'
git grep -nP '(?<!\.)\b(parseInt|parseFloat|isNaN|isFinite)\s*\('
```

## How the factory seats apply the gates

| Seat | Gate duty |
|---|---|
| Planner | Carries gate verdicts in stage state; never hands off a stage with a red gate as "done"; on **blocked**, re-plans or splits the stage. |
| Builder | Writes code + tests in the same change; runs Gate 1/2 itself before handoff; handoff message includes the commands run and their exit codes as evidence. |
| Checker | Independently re-runs Gate 1 + Gate 2 (does not trust the builder's summary), runs the Sonar sweep and the mandate/container gates; reports pass or **blocked** with the failing command. Owns Gate 3 instrumentation checks. |
| Tester | Gate 4 validation on a Coordinator test order: black-box acceptance on the frozen candidate, findings with severity, scope gaps, defect retests; verdict returns to Coordinator only. Does not read implementation for expectations. |
| Driver/human | Confirms Gate 3 proof-logs. In the submitted run the driver posts the job and accepts/rejects the final handover only — no steering. |

Factory-specific gates (same "blocked" semantics, alongside the three):
mandate genericity checker at 0 findings; service builds/runs from a clean
container with no outbound network; delivered artifact unpacked clean and
started the user way; no secrets in git history.

**Gate 4 — Validation (Tester seat).** Black-box system/acceptance checks on
the frozen candidate started from a clean state: UI automation suited to the
surface (Playwright for browser surfaces), direct service calls, positive,
negative, boundary, persistence, and regression checks derived from the
requirements wording, plus stated non-functional criteria. Findings carry
quoted requirement, steps, expected vs actual, severity, and evidence paths.
A criterion not observed is FAIL or SCOPE GAP, never a pass. Test orders go
from Coordinator to Tester only; Tester's verdict returns to Coordinator only;
the stage closes only on DevOps PASS plus Tester PASS at the same revision,
confirmed in the Coordinator's directive to the Coder.

## Handoff format

- **Gate 1:** commands + exit codes; configs added; debt/exceptions with reasons.
- **Gate 2:** suite result; changed-file list (`git diff --name-only <base>...HEAD`);
  per-file line/branch coverage; exemptions; new tests.
- **Gate 3:** grep string, exact expected proof lines in order, each `file:line`;
  then ask the user to confirm.
- **Syntax:** sweep command, changed files inspected, findings before → after (0 new).
- Any failure/skip → report **"blocked"**, not success.
