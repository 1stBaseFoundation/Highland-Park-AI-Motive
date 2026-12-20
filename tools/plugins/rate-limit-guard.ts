/**
 * rate-limit-guard — keeps a seat turn alive through provider rate limits.
 *
 * OpenCode surfaces a provider 429 as `provider.rate-limit` and the ACP client
 * (BAND) abandons the turn when it reaches the seat. This plugin adds three
 * layers:
 *
 *  1. Pacing: at least 3-4 seconds between model requests per session.
 *  2. Retry policy: transient failures retry with capped exponential backoff,
 *     honouring a `retryAfterMs` hint from the provider error.
 *  3. HTTP guard: a 429 (or transient 5xx) that survives the retry policy is
 *     re-issued at the HTTP layer, so the turn is not lost.
 *
 * No dependencies outside the runtime. Loaded from `.opencode/plugins/` in the
 * working copy, so every seat running there gets the same guard.
 */

import { Plugin } from "@opencode/plugin"

const GAP_MIN_MS = 3_000
const GAP_MAX_MS = 4_000
const BACKOFF_BASE_MS = 3_000
const BACKOFF_MAX_MS = 60_000
const BACKOFF_JITTER_MS = 500
const MAX_HTTP_RETRIES = 8

const RETRYABLE_STATUS = new Set([429, 500, 502, 503, 504, 529])
const RETRYABLE_TYPES = new Set([
  "provider.rate-limit",
  "provider.timeout",
  "provider.internal",
  "provider.unknown",
])

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

function parseRetryAfterMs(text: string): number | undefined {
  const match = /"retryAfterMs"\s*:\s*(\d+)/.exec(text)
  return match ? Number(match[1]) : undefined
}

function retryAfterFromHeaders(headers: Headers): number | undefined {
  const value = headers.get("retry-after")
  if (!value) return undefined
  const seconds = Number(value)
  if (Number.isFinite(seconds)) return Math.max(0, Math.round(seconds * 1_000))
  const date = Date.parse(value)
  if (!Number.isNaN(date)) return Math.max(0, date - Date.now())
  return undefined
}

async function retryAfterFromBody(response: Response): Promise<number | undefined> {
  try {
    return parseRetryAfterMs(await response.clone().text())
  } catch {
    return undefined
  }
}

function backoff(attempt: number, hint?: number): number {
  const base = BACKOFF_BASE_MS * 2 ** Math.max(0, attempt - 1)
  const jitter = Math.floor(Math.random() * BACKOFF_JITTER_MS)
  return Math.min(BACKOFF_MAX_MS, Math.max(hint ?? 0, base)) + jitter
}

function isRetryable(status: number | undefined, type: string): boolean {
  if (RETRYABLE_TYPES.has(type)) return true
  return status !== undefined && RETRYABLE_STATUS.has(status)
}

export default Plugin.define({
  id: "rate-limit-guard",
  async setup(ctx) {
    const lastRequestAt = new Map<string, number>()
    console.log(
      `[rate-limit-guard] loaded in OpenCode ${ctx.app.version}: gap=${GAP_MIN_MS}-${GAP_MAX_MS}ms base=${BACKOFF_BASE_MS}ms max=${BACKOFF_MAX_MS}ms httpRetries=${MAX_HTTP_RETRIES}`,
    )

    // 1. Pacing: keep consecutive model requests in one session 3-4 s apart.
    await ctx.session.hook("context", async (event) => {
      const gap = GAP_MIN_MS + Math.floor(Math.random() * (GAP_MAX_MS - GAP_MIN_MS + 1))
      const wait = (lastRequestAt.get(event.sessionID) ?? 0) + gap - Date.now()
      if (wait > 0) await sleep(wait)
      lastRequestAt.set(event.sessionID, Date.now())
    })

    // 2. Retry policy: honour retryAfterMs, otherwise 3 s, 6 s, 12 s ... 60 s.
    await ctx.session.hook("retry", (event) => {
      if (!isRetryable(event.error.status, event.error.type)) return
      const hint = parseRetryAfterMs(event.error.message)
      event.decision = { retry: true, delay: backoff(event.attempt, hint) }
    })

    // 3. HTTP guard: re-issue a throttled request instead of failing the turn.
    await ctx.session.hook("http.response", async (event) => {
      if (!event.request || !RETRYABLE_STATUS.has(event.response.status)) return

      let response = event.response
      for (let attempt = 1; attempt <= MAX_HTTP_RETRIES; attempt += 1) {
        const hint = retryAfterFromHeaders(response.headers) ?? (await retryAfterFromBody(response))
        await sleep(backoff(attempt, hint))

        let request: Request
        try {
          request = event.request.clone()
        } catch {
          return
        }
        response = await fetch(request)
        if (!RETRYABLE_STATUS.has(response.status)) break
      }
      event.response = response
    })
  },
})
