# Tester tooling reference

One-page operator/judge reference for how the Tester seat drives a running
service. Last verified on this host: 19 Dec 2026.

## What Tester reuses (host tooling, like Docker)

- **Playwright for Python**, pre-installed on the driver machine:
  - Windows host: Python 3.12.6, `playwright` 1.59.0, headless Chromium
    launch verified (`sync_playwright()` + `chromium.launch(headless=True)`).
  - WSL2 harness venv (`K:\starfield-buildathon-2026`): Playwright 1.63.0,
    used by the kickoff-kit event harness.
- Tester writes and runs its own Python scripts through its OpenCode shell.
- **No MCP browser server is attached.** The official Playwright MCP was
  evaluated and intentionally not added: OpenCode MCP configuration is shared
  by all seats on the machine, and scripted runs leave reproducible evidence
  in the repo. API validation uses Python standard library HTTP calls.

## What Tester does NOT depend on

- Playwright is **not shipped in any `stage-N/` folder** and is not installed
  in any stage Docker image; the container under test stays offline.
- No Selenium, no test-runner framework, no Windows UIA automation.

## How a test run works

1. Tester starts the frozen candidate exactly as the stage's `RUN.md` states
   (Docker or the documented user path) at the named revision.
2. UI surface: headless Chromium driven by Playwright scripts.
3. API surface: direct HTTP calls from Python stdlib, repeated as scripts.
4. Evidence (scripts, screenshots, traces, raw outputs, result summaries) is
   written under the tester evidence folder, outside `stage-N/`.
5. Verdict is binary (PASS / FAIL / SCOPE GAP / not-testable) and goes to
   `@Coordinator` only. Not-observed is never recorded as a pass.

## Re-running the factory elsewhere

Host prerequisite only: Python 3.12+ with Playwright and Chromium
(`python -m playwright install chromium` once). Like Docker, this is a
factory-host tool, not an app dependency.
