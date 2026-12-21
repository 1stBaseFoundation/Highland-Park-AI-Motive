/**
 * coordinator-guard — stops the Coordinator seat from doing build work.
 *
 * On 21 Dec a rehydrated Coordinator session on a misconfigured model
 * ignored its mandate, explored the tree, wrote and edited stage code and
 * burned ~200 requests on failing shell loops. A prompt alone cannot stop
 * that, so this plugin enforces the mandate at the tool boundary:
 *
 *  - A session is treated as the Coordinator when its system prompt carries
 *    the coordinator mandate marker, or the runtime reports the agent as
 *    "coordinator".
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

function systemText(event: unknown): string {
  const system = (event as { system?: unknown }).system
  if (!Array.isArray(system)) return ""
  return system
    .map((part) => {
      const text = (part as { text?: unknown }).text
      return typeof text === "string" ? text : ""
    })
    .join("\n")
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

    function mark(sessionID: string, reason: string): void {
      coordinatorSessions.add(sessionID)
      if (!loggedSessions.has(sessionID)) {
        loggedSessions.add(sessionID)
        logGuard(logBase, `coordinator session detected session=${sessionID} via=${reason}`)
      }
    }

    await ctx.session.hook("context", async (event) => {
      if (coordinatorSessions.has(event.sessionID)) return
      if (systemText(event).includes(MANDATE_MARKER)) {
        mark(event.sessionID, "mandate-marker")
      }
    })

    await ctx.tool.hook("execute.before", async (event) => {
      if (event.agent.toLowerCase() === "coordinator") {
        mark(event.sessionID, "agent-name")
      }
      if (!coordinatorSessions.has(event.sessionID)) return

      const tool = event.tool.toLowerCase()
      if (tool === "write" || tool === "edit") {
        if (isLookbackWrite(event.input)) return
        logGuard(logBase, `blocked tool=${event.tool} session=${event.sessionID}`)
        throw new Error(
          "[coordinator-guard] The Coordinator never writes or edits build files. " +
            "Send your room message instead, or append only to lookback/coordinator.md.",
        )
      }
      if (tool === "shell") {
        const command = (event.input as { command?: unknown }).command
        if (typeof command === "string" && READ_ONLY_SHELL.test(command)) return
        logGuard(logBase, `blocked tool=shell session=${event.sessionID}`)
        throw new Error(
          "[coordinator-guard] The Coordinator may run only read-only inspection " +
            "commands (git log/status/show/diff, Get-Content, Get-ChildItem). Use the read tool instead.",
        )
      }
    })

    console.log("[coordinator-guard] loaded: write/edit/shell blocked for the Coordinator seat")
  },
})
