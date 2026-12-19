# Docker setup (required, currently blocked)

Docker is not optional for this entry: the event harness builds every stage
folder’s `Dockerfile`, Gate 3 is a clean-container start following `RUN.md`,
and final checks run isolated (internal network, no outbound access). The
harness runs on this machine as a terminal command — a seat sandbox does not
replace the local daemon.

## Install (free for personal use)

1. Install **Docker Desktop** (personal edition), enable WSL2 integration.
2. Restart the terminal, then verify:

   ```powershell
   docker --version
   docker info
   docker compose version
   ```

   `docker info` must succeed (daemon running), not just print the client.

3. Smoke-test the rehearsal demo from the repo root:

   ```powershell
   docker compose up --build demo
   ```

   in a second terminal:

   ```powershell
   Invoke-RestMethod http://127.0.0.1:8080/health
   ```

   Expect `{"status":"ok"}`. Stop with `docker compose down` (add `-v` to
   drop the demo database volume).

## Harness environment (WSL2)

The participant guide runs harness steps inside WSL2 on Windows. From Ubuntu:

```sh
python3.12 --version   # 3.12+ required; name the interpreter explicitly
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r harness/requirements.txt
python -m playwright install chromium   # add --with-deps on Linux if needed
python -m harness --help
```

Run from the kickoff checkout. This repo is reachable in WSL2 as
`/mnt/k/Highland Park AI-motive`; a separate result repository gets the same
treatment. Seats in BAND Desktop keep using Windows absolute paths.

Two distinct Playwright installs exist and must not be conflated:

- **WSL2 harness venv** (above): the kickoff kit's own Playwright (1.63.0),
  used by the event harness.
- **Windows host** (see `docs/TESTER.md`): the Tester seat's Playwright for
  Python (1.59.0 + Chromium), used for black-box UI acceptance runs.

Stage containers under test never install Playwright and stay offline;
Playwright is only the external observer.

## Notes

- Builds may fetch dependencies; isolated judging runs have no outbound
  network at runtime. Every submitted stage folder needs its own
  `Dockerfile` and `RUN.md`, and must start from a clean clone with no
  reliance on this dev repo’s Compose file.
