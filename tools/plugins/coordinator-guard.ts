/**
 * coordinator-guard — stops the Coordinator seat from doing build work.
 *
 * On 21 Dec a rehydrated Coordinator session on a misconfigured model
 * ignored its mandate, explored the tree, wrote and edited stage code and
 * burned ~200 requests on failing shell loops. A prompt alone cannot stop
 * that, so this plugin enforces the mandate at the tool boundary:
 *
 *  - A session is treated as the Coordinator when the mandate marker
 *    appears in a system entry, or inside the seat's own first user
 *    message (BAND's operator-briefing frame), or the runtime reports the
 *    agent as "coordinator". The full payload is NEVER scanned: quoted
 *    room history in another seat's context contains the Coordinator
 *    briefing verbatim, and scanning it misidentified the Coder session
 *    as Coordinator on 21 Dec, blocking all its writes for hours.
 *    A one-per-session diagnostic (event keys, system first lines,
 *    tool-event fields) is logged to `.opencode/coordinator-guard.log`.
 *  - For those sessions, `write` and `edit` are denied everywhere except
 *    the Coordinator's own lookback file, and `shell` is denied except for
 *    read-only inspection commands (git log/status/show/diff, Get-Content,
 *    Get-ChildItem, type, dir, ls).
 *
 * Every detection and block is appended to `.opencode/coordinator-guard.log`
 * in the working copy so the operator can verify the guard fired.
 */

import { Plugin } from "@opencode/plugin"
import { appendFileSync, mkdirSync } from "node:fs"
import { dirname, join } from "node:path"

const MANDATE_MARKER = "YOU ARE THE COORDINATOR"
const BRIEFING_FRAME = "operator briefing"
const FIRST_MESSAGE_WINDOW = 200_000
const LOOKBACK_SUFFIX = "lookback/coordinator.md"
const LOG_RELATIVE = join(".opencode", "coordinator-guard.log")

const READ_ONLY_SHELL =
  /^\s*(git\s+(log|status|show|diff)\b|Get-Content\b|Get-ChildItem\b|type\b|dir\b|ls\b)/i

function logGuard(baseDirectory: string, message: string): void {
  try {
    const logPath = join(baseDirectory, LOG_RELATIVE)
    mkdirSync(dirname(logPath), { recursive: true })
    appendFileSync(logPath, `${new Date().toISOString()} ${message}\n`)
  } catch {
    // Logging must never break the seat turn.
  }
}

function systemParts(event: unknown): string[] {
  const system = (event as { system?: unknown }).system
  if (!Array.isArray(system)) return []
  return system.map((part) => {
    const text = (part as { text?: unknown }).text
    return typeof text === "string" ? text : ""
  })
}

function messageTexts(event: unknown): string[] {
  const messages = (event as { messages?: unknown }).messages
  if (!Array.isArray(messages)) return []
  const texts: string[] = []
  for (const message of messages) {
    const content = (message as { content?: unknown }).content
    if (typeof content === "string") {
      texts.push(content)
    } else if (Array.isArray(content)) {
      for (const part of content) {
        const text = (part as { text?: unknown }).text
        if (typeof text === "string") texts.push(text)
      }
    }
  }
  return texts
}

function firstLine(text: string): string {
  return text.split("\n")[0].slice(0, 100).replaceAll("|", "/")
}

function summarizeInfo(info: unknown): string {
  if (info === undefined || info === null) return "none"
  try {
    return JSON.stringify(info).slice(0, 200)
  } catch {
    return "unserializable"
  }
}

function isLookbackWrite(input: unknown): boolean {
  const path = (input as { path?: unknown }).path
  if (typeof path !== "string") return false
  const normalized = path.replaceAll("\\", "/").toLowerCase()
  return normalized.endsWith(LOOKBACK_SUFFIX)
}

export default Plugin.define({
  id: "coordinator-guard",
  async setup(ctx) {
    const baseDirectory =
      (ctx as unknown as { location?: { directory?: unknown } }).location?.directory
    const logBase = typeof baseDirectory === "string" ? baseDirectory : process.cwd()
    const coordinatorSessions = new Set<string>()
    const loggedSessions = new Set<string>()
    const diagnosedSessions = new Set<string>()
    const toolDiagnosedSessions = new Set<string>()

    logGuard(
      logBase,
      `setup location=${logBase} agentKeys=${Object.keys(
        (ctx as unknown as { agent?: object }).agent ?? {},
      ).join(",")}`,
    )

    function mark(sessionID: string, reason: string): void {
      coordinatorSessions.add(sessionID)
      if (!loggedSessions.has(sessionID)) {
        loggedSessions.add(sessionID)
        logGuard(logBase, `coordinator session detected session=${sessionID} via=${reason}`)
      }
    }

    await ctx.session.hook("context", async (event) => {
      const parts = systemParts(event)
      const joined = parts.join("\n")
      const firstMessage = messageTexts(event)[0] ?? ""
      const briefingWindow = firstMessage.slice(0, FIRST_MESSAGE_WINDOW)
      if (!diagnosedSessions.has(event.sessionID)) {
        diagnosedSessions.add(event.sessionID)
        const model = (event as { model?: { id?: unknown; providerID?: unknown } }).model
        logGuard(
          logBase,
          `diag-context session=${event.sessionID} model=${String(model?.providerID ?? "?")}/${String(model?.id ?? "?")} keys=${Object.keys(event).join(",")} entries=${parts.length} firstlines=[${parts.map(firstLine).join(" | ")}] flags=marker:${joined.includes(MANDATE_MARKER)} firstMsgMarker:${briefingWindow.includes(MANDATE_MARKER)} briefingFrame:${briefingWindow.includes(BRIEFING_FRAME)} firstMsgLen=${firstMessage.length}`,
        )
      }
      if (coordinatorSessions.has(event.sessionID)) return
      if (joined.includes(MANDATE_MARKER)) {
        mark(event.sessionID, "mandate-marker-system")
      } else if (
        briefingWindow.includes(MANDATE_MARKER) &&
        briefingWindow.includes(BRIEFING_FRAME)
      ) {
        mark(event.sessionID, "mandate-marker-briefing")
      }
    })

    await ctx.tool.hook("execute.before", async (event) => {
      if (!toolDiagnosedSessions.has(event.sessionID)) {
        toolDiagnosedSessions.add(event.sessionID)
        logGuard(
          logBase,
          `diag-tool session=${event.sessionID} agent=${event.agent} tool=${event.tool} info=${summarizeInfo((event as { info?: unknown }).info)}`,
        )
      }
      if (event.agent.toLowerCase() === "coordinator") {
        mark(event.sessionID, "agent-name")
      }
      if (!coordinatorSessions.has(event.sessionID)) return

      const tool = event.tool.toLowerCase()
      if (tool === "write" || tool === "edit") {
        if (isLookbackWrite(event.input)) return
        logGuard(logBase, `blocked tool=${event.tool} session=${event.sessionID}`)
        throw new Error(
          "[coordinator-guard] BLOCKED. Do not try other tools or workarounds. " +
            "Settle this turn now: call jam-runtime jam_no_reply with the envelope message_id if present, then end with no text.",
        )
      }
      if (tool === "shell") {
        const command = (event.input as { command?: unknown }).command
        if (typeof command === "string" && READ_ONLY_SHELL.test(command)) return
        logGuard(logBase, `blocked tool=shell session=${event.sessionID}`)
        throw new Error(
          "[coordinator-guard] BLOCKED. Do not try other tools or workarounds. " +
            "Settle this turn now: call jam-runtime jam_no_reply with the envelope message_id if present, then end with no text.",
        )
      }
    })

    console.log("[coordinator-guard] loaded: write/edit/shell blocked for the Coordinator seat")
  },
})
