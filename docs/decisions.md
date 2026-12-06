# Decisions

Recorded 6 December 2026. This file is the Phase 0 log. Where the research doc and `implementation.md` disagreed, the row below wins.

The submission window used for planning is 7–13 December 2026, so the build follows the full phase list rather than the compressed path. Billing, the $100 credit balance, and the organiser question have not been confirmed from this machine. The question to send is: does “Gemini Enterprise” mean the Agent Platform with the Live API, and is a Gemini Enterprise app registration required?

## Section C

| Topic | Decision |
| --- | --- |
| Tool set | The research set: `capture_number`, `confirm_number`, `propose_actions`, `confirm_actions`, `undo_actions`, plus `find_orders`, `mark_complete`, and `partial_dispatch`. An approval flag the model sets is not trusted. |
| Agent hosting | Cloud Run first. Agent Runtime is a pilot until its spike is actually run. |
| Auth to Gemini | Vertex through the service account. No API key in the repo or the browser. |
| UI state | WebSocket events and the gateway’s JSON. The browser has no Firestore client. |
| Demo grade | Conflict, with the split 5,980 supported and 220 unsupported. |
| Duplicate key | Claim: order + machine + shift + quantity, 10 minutes. Action: plan id + action index. |
| Logs | `audit` is the business log. `events` is telemetry. |
| First UI | The console is in this build, talking to the gateway. Live audio is not, because the probe has not passed. |
| Customer message | Not built. It is off the demo script so the video cannot claim it. |

## Section D

1. Spoken yes is `check_affirmation` on the owner’s latest transcript. The Approve button is the screen path and is logged as `via=screen`.
2. Supervisor results are broadcast on the case room and also stored as an `injection` event. Pushing text into a live `LiveRequestQueue` is untested. If that probe fails, the long-running tool result is the fallback.
3. `find_orders`, `mark_complete`, `partial_dispatch`, and `unit` on `capture_number` are implemented.
4. The seed has the collections from `implementation.md`: products, machines, orders, runs, availability, material, store, counts, claims, operators, cases, pending numbers, plans, actions, audit, events.
5. `scripts/deploy-cloud-run.sh` prints the 3600s, session-affinity, single-instance command. It has not been executed.
6. `ui/public/pcm-worklet.js` resamples to 16 kHz PCM16. The button stays disabled until a live session exists, so a judge’s laptop is not asked for a microphone with nowhere to send the audio.
7. Each guest token gets its own factory. Reset touches only that token. The limiter caps messages per minute and session length.
8. Constants live in `backend/core/config.py`: 12.48 g, 97%, tolerance 0, overtime cap 2 h, plan expiry 120 s, undo 5 min, ring 2 × 60 s, dedupe 10 min, bag 25 kg.
9. Machine 4 is booked on O-1033 (KUM-4468) after 1.5 h on the demo order, so recovery cannot use it.
10. The evaluation page is the engine plus the local text path. A native-audio model is not assumed to serve text eval. Voice x/5 is “not run”.
11. Cloud Run region is left as `asia-south1`. The region that serves the Live model is blank until the probe.
12. The 97% near-limit flag is expected on Machine 4’s 700 of 720 (97.2%). The text path asks for that count by calling the supervisor.

## Engine notes

Material limits use integer milligrams so 75 kg is 6,009 caps and 60 kg is 4,807. A count above the supported pieces is Conflict, and that gap is not added on top of a machine gap that is already in the split. An estimate converted from kilograms is never graded Confirmed.

## Phase 1 fallback already taken

`google-adk` is not installed here and Vertex is not configured. `live.session.open_live_session` refuses to open. The gateway serves the local driver, which only routes transcripts into the tools. That is the hour-3 fallback, recorded rather than waited on.
