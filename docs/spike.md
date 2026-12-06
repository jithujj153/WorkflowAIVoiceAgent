# Phase 1 spike

Measured on 6 December 2026 against `gemini-3.8-live` in `asia-south1`, from this workspace.

| Probe | Result | Fallback in use |
| --- | --- | --- |
| 1. Barge-in | Not shown on 6 Dec 2026. A 0.5 s tone sent during playback did not set `interrupted` | The driver still applies the finished transcript. A second speaker was not recorded |
| 2. Slow tool stays responsive, and ADK sends blocking behaviour | Pass on 6 Dec 2026 for the session staying up. `ping` slept 2 s, the call returned, and audio followed. Input during that sleep was not measured | The driver still applies the transcript if the tool does not |
| 3. Inject text into a live owner session | Pass on 6 Dec 2026. `speak("Supervisor ne M4 pe 700 confirm kiya.")` was spoken back, including "700" | The same sentence is sent on the owner live queue when a supervisor number is confirmed |
| 4. Transcripts and `usage_metadata` | Pass on 6 Dec 2026. One turn reported `tokens_in` 79 and `tokens_out` 55. Cost is not computed from that | Token counts are written onto the latest case event when the API sends them |
| 5. Session resumption | Pass on 6 Dec 2026. The first session returned a handle. A second session opened with that handle and returned audio | The gateway stores the handle for that guest, case, and role and passes it on the next socket |
| Deployed Hinglish loop and p50 time to first audio | Not run. One tool turn reached first audio in 4.2 s. That is a single sample, not a p50 | No latency number is shown in the UI |
| Spoken hello, `gemini-3.8-live`, `asia-south1` | Pass on 6 Dec 2026. The probe printed `audio=True` in 3.7 s | Click the microphone to open a live session for that model |
| Case 4 by voice, 3 of 5 runs | Not run | The typed case 4 path still runs in the test suite |
| 15 tuning utterances | Not run | No voice score is recorded |
| Agent Runtime bidirectional streaming | Not run | Labelled pilot |

Hour-3 decision: do not block the rest of the build on ADK. The tools, gates, and console run without it. Switch the gateway to `open_live_session` only after probes 1–5 have a pass or a written failure on a machine that has Vertex access.

The evening probes called Vertex. Token counts were returned. A rupee cost is not calculated from them.
