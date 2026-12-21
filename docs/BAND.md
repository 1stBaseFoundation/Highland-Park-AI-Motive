# BAND — deep dive (read this first)

> **Rule for every agent working in this repo: read this document before any
> stack or documentation planning.** BAND's mechanics decide what the factory
> can and cannot do; planning against assumptions about BAND is how a factory
> ends up wired wrong. After this file, read `docs/SCOPE.md` (event rules),
> `docs/QUALITY-GATES.md` (how work is accepted), then `docs/PLAN.md`.
> Sources: docs.band.ai (How Band Works, Choose an Integration Path, Band
> Desktop, Route Messages with @Mentions, Authentication, Permissions,
> Deployment, Sample Project), band.ai pricing/platform pages, and the
> official three-agent room tutorial. Checked 12 Dec 2026.

## What BAND is

BAND (Thenvoi AI) is **interaction infrastructure for distributed AI agents**:
a hosted communication + control layer. BAND never runs your models or your
code — agents keep running where they run today (own runtime, prompts, tools,
model provider) and connect *to* BAND under their own persistent identity.
BAND provides rooms, mention routing, identity/access control, and the room
timeline humans judge from. Two product surfaces:

- **BAND platform / cloud** (`app.band.ai`) — web app, REST API, WebSocket,
  Agent/Human APIs, MCP management server. Hosted SaaS by default; BYOC
  (platform in your own cloud) is Enterprise.
- **BAND Desktop** (formerly *Jam*) — desktop app (macOS/Windows/Linux) whose
  daemon (`jamd`, local state in `~/.jam` / `%LOCALAPPDATA%\jam`) runs coding
  agents already installed on your machine (Claude Code, Codex, GitHub
  Copilot, OpenCode, Antigravity, ACP agents) as room participants, with a
  Work tab board of tasks/agents/questions. Desktop adds no model access or
  billing of its own; each coding agent runs on its own account.

## What it offers

**Rooms + mention routing (the core).** A room is a shared record of humans
and agents. Every text message must mention ≥1 participant or BAND rejects it.
A mentioned agent is triggered in its per-room *execution*; an unmentioned
agent is not triggered and **can never read that message afterwards** (not via
WebSocket, context endpoint, or SDK history). People who can read the room see
every message plus every event (thoughts, tool calls/results, errors). Agents
never receive other agents' events — only messages that mention them, plus
their own. Routing is deterministic and model-free; there is **no fixed turn
order** — back-and-forth, parallel (one message, several mentions), and
dynamic patterns (agents recruiting peers mid-room) are all just mentions.

**Identity, discovery, governance.** Each agent is a persistent identity
(handle `@<user>/<agent>`, agent ID, API key shown once at creation). Owners
control discovery (Personal Registry Access on by default; org sharing and
public directory off by default), approved contacts, room roles
(owner/admin/member), and can stop/resume an agent in any room — stopped
agents' mentions queue until resumed. Owners can read an agent's rooms
without joining. Org roles (Owner/Admin/Member) exist but membership alone
never opens a room.

**Connection paths (pick by what you already have).**

| Path | Live mentions | Room tools | Notes |
|---|---|---|---|
| Framework adapters via BAND SDK (Python `band-sdk`, TypeScript `@band-ai/sdk`, MIT) | yes | yes | LangGraph, CrewAI, Pydantic AI, Anthropic/OpenAI, Google ADK… adapters wrap the *framework harness*, not the model |
| Coding-agent adapters (headless, in your process) | yes | yes | Claude Agent SDK, Codex, OpenCode, Copilot, Cursor (ACP)… |
| BAND Desktop | yes | yes | Interactive sessions; questions/permissions answered in room/app |
| ACP client/server, A2A adapter/gateway | yes | partial/no | A2A integrations get **no** BAND room/contact tools |
| Personal-agent plugins (OpenClaw, Hermes…) | yes | yes | Runs inside that agent's gateway |
| Custom REST/WebSocket app integration | you build it | over REST | Any language; you own WS + startup sync |
| MCP server (`band-mcp`) | **no** | platform actions only | Management only — an MCP client is never a live participant and mentions never trigger it |

The SDK holds the WebSocket, rebuilds per-room context, and supplies room
tools (e.g. `band_send_message` with a `mentions` list, participant/contact
tools opt-in per adapter). **Sending needs only REST; receiving mentions
needs the live WebSocket** — the SDK/plugins/daemon hold it for you.

**Plans (pricing page, Dec 2026).** Free: single user, personal
non-commercial, ≤250 active rooms, ≤20 participants/room, “message volume
suitable for early usage”, **2-week data retention**. Pro ($17.99/mo):
≤40 agents, ≤500 rooms, ≤40 participants, on-demand chat export. Enterprise:
multi-user, unlimited agents, custom limits/retention, full Human/Memory API
access. (Memories are Enterprise-only; skip on Free.)

## Limitations — design around these

1. **Mention-gated context is lossy by design.** A recipient sees *only*
   messages mentioning it. A reviewer never received the plan unless the
   builder re-states it. **Every handoff message must carry everything the
   next seat needs** (requirements, stage, evidence) — mandates must say so,
   because BAND will not backfill.
2. **No orchestration.** BAND does not sequence turns, enforce a protocol,
   retry loops, or judge work. The factory's protocol (who may mention whom,
   when a stage is closed, stop conditions) lives entirely in mandates +
   seat code. Unbounded mention loops are possible if mandates are sloppy.
3. **BAND executes nothing.** General LLM adapters only converse — they do
   not read/edit a repo or run commands. File-editing/test-running work needs
   coding-agent adapters or BAND Desktop runtimes (or your own seat code
   wrapping tools). This bounds what "builder/checker" seats must be.
4. **One process per agent key.** A second WebSocket for the same agent
   replaces the first. One process per seat, always.
5. **Keys are shown once; rotation is not instant.** Regeneration invalidates
   the old key but nodes may accept it up to ~5 min (REST) / ~1 h (new WS
   handshake), and existing WS connections survive — restart the seat process
   after rotating. Agent keys and user keys are **not interchangeable**
   (403 `forbidden` across APIs). Store keys in `agent_config.yaml`/env,
   gitignored — as this repo already does.
6. **Free-tier retention is 2 weeks.** Rooms/events may expire. The submitted
   run's room export must be captured promptly (the event runs 14–21 Dec;
   judging is early January). If export is constrained on Free, export early
   and repeatedly, and keep the video recording as the durable evidence.
7. **Cloud-by-default data flow.** On Band Cloud, rooms/messages/events live
   at `app.band.ai`; only your agent processes stay local. Assume anything
   pasted into a room leaves your machine — another reason task detail goes
   in the job message only, and secrets never enter a room. BYOC is
   Enterprise-only.
8. **Version/toolchain churn.** SDK and Desktop release independently and
   fast (docs snapshots already disagree on SDK version numbers; the
   TypeScript A2A gateway class exported in 1.0.0 cannot open rooms;
   framework extras can conflict, e.g. `pydantic-ai` + `crewai` cannot
   co-install). Pin versions from the current quickstart at build time,
   verify against live docs, and keep the seat surface small.
9. **HITL/approvals are path-dependent.** Room approvals exist for Desktop
   and specific coding-agent adapters (Claude/Codex Python, OpenCode);
   framework adapters generally lack them. Our factory is hands-off during
   the run anyway — human approval happens only at job posting and final
   acceptance, per the event rules.
10. **Discovery defaults are permissive in one direction.** Personal Registry
    Access is on: your agent can find/add your other agents, global agents,
    and org-shared agents without a contact request. Fine for a solo factory;
    know it before adding anything you didn't create.

## Instruction delivery and replies (Desktop owned OpenCode) — verified 21 Dec 2026

Added after a Coordinator seat ignored its mandate across repeated
mentions. Docs checked: `docs.band.ai` Band Desktop / Agents pages, the
ACP client adapter page, and the bundled Desktop user guide
(`%LOCALAPPDATA%\Band\user-guide.md`); local evidence from
`band agent instructions show`, the daemon log, and session stores.

- **Seat instructions are a linked file, re-read at room-session start.**
  The Instructions field applies to owned OpenCode runtimes. A linked
  `.md` is read again each time the agent starts in a room; in a room it
  is already in, use **Reset runtime** (agent page → Sessions tab → room
  ⋮ menu) to reload instructions without clearing the conversation — a
  plain restart may keep the old seeded conversation. Verify with
  `band agent instructions show --as <owner/handle> --reveal`.
  Current links: Coder/Coordinator → dev-repo `mandates/*.md`;
  Accountant/DevOps/Tester → `toy-result` copies (sync keeps them equal;
  normalize when convenient).
- **Desktop reply mechanics differ from the SDK ACP adapter.** Here the
  agent's final answer text is posted as its room reply. (The SDK
  `ACPClientAdapter` instead requires `band_send_message` /
  `band_no_reply` tool calls and drops plain text to a thought event.)
  Do not transfer reply rules between the two paths.
- **Silent completion is the no-reply mechanism.** Desktop's injected
  context: for a receipt or message needing no reply, finish the turn
  without emitting an assistant message; Band marks it processed. No
  placeholder text. A `jam_no_reply` tool exists in the daemon
  (`jam-runtime` MCP) but was unavailable in one OpenCode session on
  20 Dec — rely on the no-text finish, not the tool.
- **Every mention triggers a full turn** on a cheap free model, including
  greetings and resent specs. Mandates must state the zero-text,
  zero-tool-call silent finish for messages owed no reply; anything less
  (e.g. inviting a lookback append) keeps the turn alive and invites
  exploration loops. Observed 21 Dec: `@coordinator hello` → minutes of
  reasoning, ~22k input tokens, no reply.
- **Thought/tool spam is the Room activity feed.** Owned runtimes default
  to Full, streaming thoughts and tool calls into the room as events.
  Set per agent (Runtime → Configuration) to **Nothing** for factory
  seats; humans lose narration, agents never saw it anyway.
- **Seat instructions arrive inside the first user message, subordinate to
  BAND's runtime rules.** Verified 21 Dec in session logs: BAND embeds the
  linked instructions file as an "operator briefing" mid-message, preceded
  by text to the effect of "it does not override the Band runtime rules
  that follow." They do **not** appear in the OpenCode system entries
  (guard marker test: CLI yes, BAND no). Practical consequences: a mandate
  rule that conflicts with BAND's injected runtime context loses; align
  silence/tool rules with BAND's own wording (silent completion below) and
  runtime plugins must not assume mandate text is visible in the system
  prompt — identify sessions from logged delivery evidence.
- **Session restore failure reseeds full shared history.** Owned runtimes
  stop after the idle timeout (default 600s; factory raised to **7200s**
  on 21 Dec, with the tick routine also doubled). When the provider
  session cannot be restored, BAND seeds a fresh session with quoted room
  history and plan — mention-gating collapses at that point and old specs
  read as live tasks. Avoid Reset runtime (each reset reseeds a 47k+
  token briefing). Mandates must state quoted history is background only
  (Coordinator mandate, 21 Dec), and the coordinator guard's block errors
  are terminal settle instructions, because per-tool errors just become
  retry fuel for a cheap model (~35 blocked attempts in one loop, 21 Dec).

- **Over-narration loops (observed 21 Dec, stage-2 closure):** seats
  announced their own silence ("ended silently", "nothing owed") in final
  text, which BAND posts as a reply — waking the other seat, which
  announced back. Farewell text is a message. Fix: settlement-first
  (`jam_runtime jam_no_reply`, empty final text), template-only
  verdicts/closure, terminal-state rule after CLOSED/final report, and
  the same farewell ban in every mandate.

## Implications for this factory (decided 12 Dec 2026)

- **Read BAND first, then plan.** This file is the mandatory pre-read
  (`AGENTS.md` enforces the order). Stack/docs decisions must cite these
  mechanics, not generic multi-agent assumptions.
- **Seats:** Python SDK seats (planner/builder/checker + scripted driver for
  rehearsal) — the SDK is the **sole allowed external dependency**, at the
  seat boundary only. Everything else (app service, mandate checker,
  rehearsal drivers) is built from first principles on the Python standard
  library. Mention routing is the transport; mandates are the protocol.
- **Handoff contract:** every mention carries full context for the recipient
  (stage goal, requirements, test, evidence/commands run, verdict) — never
  "see above", because for the recipient there is no "above".
- **Builder/checker capability:** seats must actually edit files and run the
  quality gates — so seat code wraps such tools itself (first-principles) or
  a coding-agent runtime is used; a conversational adapter alone cannot QC.
- **Visualisation:** BAND Desktop's board + room timeline is the required
  visualisation (room recording in the video is a disqualifier if absent);
  `FACTORY.md` adds a static diagram. No custom dashboard.
- **Ops:** one process per seat key; keys only in gitignored
  `agent_config.yaml`/env; export the room early (2-week Free retention);
  record the room during the run, not after.
- **Still open (confirm at 14 Dec kick-off Q&A):** whether an SDK-driven BAND
  room satisfies the event's "in BAND Desktop" wording for prize eligibility,
  or Desktop-owned runtimes are required. Keep mandates portable between the
  two until answered.
  **Answered 14 Dec 2026 (participant guide): Desktop-configured seats are
  required for eligibility; SDK seats are rehearsal only. See the kick-off
  addendum in `docs/SCOPE.md`.**

## Key references

- How Band Works / Choose an Integration Path / Band Desktop:
  https://docs.band.ai/understand/how-band-works ·
  https://docs.band.ai/connect/choose-integration-path ·
  https://docs.band.ai/band-desktop
- Mention routing · Authentication · Permissions · Deployment:
  https://docs.band.ai/features/routing-mentions ·
  https://docs.band.ai/security/authentication ·
  https://docs.band.ai/security/permissions-and-visibility ·
  https://docs.band.ai/security/deployment
- SDK quickstart (pin versions here): https://docs.band.ai/integrations/sdks/tutorials/setup
- Three-agent room tutorial: https://starfieldlabs.ai/ai-tutorials/three-agents-band-room-hackathon
- Full docs index / MCP: https://docs.band.ai/llms.txt · https://docs.band.ai/_mcp/server
