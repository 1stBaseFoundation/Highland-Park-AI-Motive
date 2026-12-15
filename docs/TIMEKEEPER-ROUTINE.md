# Timekeeper routine spec (local tick)

The Timekeeper seat cannot start itself on a timer, and no external service
can reach this private network. The tick therefore runs locally: Band
Desktop's own Routines scheduler (local daemon) posts a prompt into the
active room every hour. Fallback if custom routines are unavailable in
this build: Windows Task Scheduler hourly POSTing to the
Timekeeper seat wake webhook (outbound only, payload format as shown on the
seat's webhook panel).

## Routine definition

| Field | Value |
|---|---|
| Name | `timekeeper-tick` |
| Schedule | Every 1 hour (chosen 15 Dec; see rationale below), all week (disable outside active runs) |
| Target | The active rehearsal/submitted room, as a new message |
| Message | See template below |

Message template (verbatim):

```text
@Timekeeper tick: check pending handoffs. Read lookback/timekeeper.md, the
last three entries in each lookback file that touch a pending handoff, and
recent git log. Apply your mandate: chase at 30 and 60 minutes of silence,
or escalate once to @Coder where the last-three context shows a stall.
Otherwise stay silent in the room and record the tick in your lookback file.
```

## Why hourly, not 15 minutes

Observed 15 Dec: an Ultra turn can think for 6–7 minutes, and each tick
costs Timekeeper a full turn reading the lookback files and git log.
15-minute ticks would burn most of the seat’s turns and request budget on
empty checks, and risk chasing seats that are merely mid-generation.
Hourly ticks accept slower worst-case detection (a dead seat is caught
within ~1 hour instead of ~30 minutes); the mandate compensates by
requiring last-three-lookback evidence — a seat with recent lookback
entries or commits is alive and is never chased, however old its pending
handoff is. Silence across every source for a full hour is a genuinely
dead or stuck seat.

## Lifecycle

1. **Enable** the routine immediately before dispatching a stage.
2. **Disable** it immediately after the Coder posts the final stage report.
   Silent ticks send no room message, but a tick landing after the final
   report would extend the room's first-to-last-message span (the delivery
   time tiebreak) for no benefit.
3. One routine per active room. Never point it at a room whose run is
   finished.
4. The routine is local infrastructure, not a seat: it never posts anything
   else, and its messages are ticks, not steering — the Timekeeper's
   mandate caps chases (2) and escalations (1) per pending handoff.

## Fallback: Task Scheduler + webhook (only if Routines cannot schedule)

1. On the Timekeeper seat, enable “Wake this agent up with a webhook” and
   copy the webhook URL from its panel.
2. Create a Task Scheduler task: trigger every 15 minutes while enabled,
   action `curl.exe -X POST <webhook-url>` with the payload format shown on
   that panel.
3. Same enable/disable lifecycle as above.
