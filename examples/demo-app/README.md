# Rehearsal demo app

This is a placeholder service used only to rehearse the dark-factory pipeline
before the secret task is revealed. **It is not the submitted hackathon app.**
The submitted service will replace it once the real task is known; mandates
never reference this demo.

The service is a tiny task tracker built only on the Python standard library:
business logic and SQLite storage live in `examples/demo_app/core.py`, and the
thin HTTP layer lives in `examples/demo_app/service.py`.

## Run locally

From the repository root:

```powershell
.venv\Scripts\python.exe -m examples.demo_app.service --host 127.0.0.1 --port 8080 --db-path examples/demo-app/data/tasks.db
```

Then check it:

```powershell
Invoke-RestMethod http://127.0.0.1:8080/health
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8080/tasks -ContentType application/json -Body '{"title":"Rehearse the factory"}'
Invoke-RestMethod http://127.0.0.1:8080/tasks
```

## Run in a container

Build from the repository root (the Dockerfile copies only the demo package
and installs nothing):

```powershell
docker build -f examples/demo-app/Dockerfile -t highland-demo .
docker run --rm --network none -p 8080:8080 highland-demo
```

The container needs no outbound network at runtime: it serves from the
standard library only and stores tasks in SQLite under `/data/tasks.db`.

## API

- `GET /health` → `{"status":"ok"}`
- `POST /tasks` with `{"title":"..."}` → created task (`201`)
- `GET /tasks` and `GET /tasks?state=open` → `{"items":[...]}`
- `GET /tasks/{id}` → one task
- `PATCH /tasks/{id}` with `{"state":"doing|done|open|cancelled"}` → updated task
- `DELETE /tasks/{id}` → `{"deleted":{...}}`

Valid states are `open`, `doing`, `done`, and `cancelled`. Invalid transitions
and malformed input return JSON errors with `400`; missing tasks return `404`.

## Tests

From the repository root:

```powershell
.venv\Scripts\python.exe -m pytest examples/demo-app/tests -q
```
