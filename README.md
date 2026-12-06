# Pakka

Pakka checks a factory claim against machine time and material before it answers the owner. Every quantity is computed in `backend/core`. The console does not grade or count on its own.

One Cloud Run service in `asia-south1` serves the console and the API. It runs `gemini-3.8-live`. The factory has 10 open orders. **Cases** lists them. **New voice check** opens the Friday order and starts listening.

Click the microphone, speak, then pause. Listening stays open at least 8 seconds. A confirmed supervisor number is spoken into the owner's open session. The typed Send button uses the same driver. A spoken sentence is applied once, so a live tool call does not write a second plan.

## Gemini Enterprise capability

Pakka runs on the Gemini Enterprise Agent Platform. The live model is `gemini-3.8-live` in `asia-south1`. The Agent Development Kit holds the session. Cloud Run sets `GOOGLE_GENAI_USE_VERTEXAI` and `GOOGLE_GENAI_USE_ENTERPRISE`. The runtime service account calls Vertex. The browser never holds a key.

The owner session can call `find_orders`, `verify_order`, `get_evidence`, `propose_actions`, and `confirm_actions`. The supervisor session can call `get_case`, `get_evidence`, `capture_number`, and `confirm_number`. Each tool uses the same driver as Send. The model then speaks the sentence the engine returned. A confirmed supervisor number is injected into the owner's live session. A dropped socket resumes from the handle the platform returns. When the API sends `usage_metadata`, the latest case event stores the token counts.

Speech is Hinglish. A correction inside one sentence, such as “nau sau… nahi, saat sau”, keeps the last number. The server reads that number back in digits and in words before it writes the count. The supervisor can give the count. Only the owner can approve the plan.

## Use case and business impact

The user is the owner of a small injection-moulding job shop. The question is whether a promised quantity will ship. The floor answer is a spoken claim. Pakka checks it against machine time and material before the owner repeats it to the customer.

On the Friday order the claim is 10,000 caps. The first grade is Conflict: 5,280 supported and 920 unsupported, and the written claim is 191 pieces over the material on hand. After the supervisor corrects 900 to 700, the unsupported gap is 220 and Machine 4 is at 97.2% of its limit. The recovery plan is overtime plus one 25 kg bag. Undo stays open for 5 minutes. After that the server refuses and flags a manual fix.

One check changes the promise from the spoken total to the quantity the log supports, drops the corrected-away number, and keeps overtime with the owner. The same console lists 10 open orders. A rupee cost per check is not derived from the single token sample in `docs/spike.md`.

## Run it

The typed check needs no Google credentials.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
pytest
uvicorn app:app --app-dir backend --port 8080
```

In another terminal:

```bash
cd ui
npm install
npm run dev
```

Open http://localhost:5173. The first load creates a guest token in this browser. Reset clears only that token. Restarting the API clears the in-memory factory. The browser token stays and seeds a new one.

To turn the microphone on locally, start the API with the same variables Cloud Run uses:

```bash
export GOOGLE_GENAI_USE_VERTEXAI=TRUE
export GOOGLE_GENAI_USE_ENTERPRISE=TRUE
export GOOGLE_CLOUD_PROJECT=pakka-516909
export GOOGLE_CLOUD_LOCATION=asia-south1
export LIVE_MODEL_ID=gemini-3.8-live
export PAKKA_LIVE_PROBE=gemini-3.8-live
uvicorn app:app --app-dir backend --host 127.0.0.1 --port 8080
```

`open_live_session()` still raises. Tests never open Vertex. A real socket uses `LiveCall.open` only when `PAKKA_LIVE_PROBE` matches `gemini-3.8-live`.

## Friday case

1. Send “Gupta ji ka order” and the assistant asks which of the two Gupta orders.
2. Send “Gupta ji ke 10,000 cap Friday jayenge? Pakka batao.” The grade is Conflict: 5,280 supported, 920 unsupported, and the raw claim is 191 over the material limit.
3. Open Supervisor, answer, and send “nau sau machine four pe nahi, saat sau”, then “haan”. On the public service the supervisor microphone does the same thing.
4. The grade becomes Conflict, 5,980 supported and 220 unsupported. Machine 4 is flagged at 97.2% of its limit.
5. Say “Suresh nahi, Imran ko lagao”, then “Haan, karo”. Plan v1 never executes. The action keys are the plan id plus the action index.
6. Undo within 5 minutes. After that the server refuses and flags a manual fix.

“Replay Friday check” runs that script through the engine with no model call. Each case's composer is filled with a question built from that order.

## Tests

`pytest` covers the engine, the recovery arithmetic, the gates, the text-path report, guest isolation, the WebSocket, and the rule that one spoken sentence is applied once. It does not call Google.

```bash
python eval/run_eval.py
python eval/replay.py
```

`replay.py` writes an empty benchmark when `eval/audio/test` has no recordings. That is intentional.

## Deploy

`sh scripts/deploy-cloud-run.sh` from the repository root builds the console and the API and deploys `pakka-gateway`. Minimum instances stays at 1 so the voice socket does not cold-start. `docs/deploy.md` has the scale-to-zero command for after the demo.

## What is still open

These were measured on 6 Dec 2026 against `gemini-3.8-live` in `asia-south1`: a spoken hello returned audio in 3.7 seconds, a tool that slept 2 seconds still returned audio, injecting a supervisor sentence was spoken back, one turn reported 79 input tokens and 55 output tokens, and a second session resumed from the handle the server returned. No rupee cost is calculated from the token counts. One tool turn reached first audio in 4.2 seconds. That is a single sample, not a p50. The UI does not show a latency number or a voice score.

A test tone during playback did not interrupt the model. Case 4 has not been run by voice three times, and the 15 tuning utterances are not recorded. Agent Runtime, the Agent Evaluation console, Cloud Trace, and the noisy-number benchmark are still pilots. `docs/spike.md` has the probe table.
