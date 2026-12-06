# Deploy log

Recorded 6 December 2026. Project `pakka-516909`, region `asia-south1`, account `jithujj153@gmail.com`.

The live service is https://pakka-gateway-758329650012.asia-south1.run.app. One Cloud Run service serves the console and the API. Firebase Hosting is not used.

The commands below are the ones that were run, in order. The Agent Development Kit section at the end has not been run. Installing it does not turn on push to talk.

## 1. Google Cloud CLI

```sh
curl -fsSL https://sdk.cloud.google.com -o /tmp/install-gcloud.sh
bash /tmp/install-gcloud.sh --disable-prompts --install-dir "$HOME"
export PATH="$HOME/google-cloud-sdk/bin:$PATH"
gcloud config set disable_usage_reporting true
gcloud --version
```

The installer reported that it could not run the interactive macOS Python installer. The CLI still ran. This machine used Google Cloud SDK 594.0.1.

## 2. Sign in and select the project

```sh
gcloud auth login --update-adc --brief
gcloud config set project pakka-516909
gcloud projects describe pakka-516909 --format='value(projectId,projectNumber,lifecycleState)'
gcloud billing projects describe pakka-516909 --format='yaml(billingAccountName,billingEnabled)'
```

The project was `ACTIVE`. Billing was enabled. The project number is `758329650012`.

## 3. First deploy attempt

`scripts/deploy-cloud-run.sh` enables the APIs, creates `pakka-runtime`, grants it Vertex AI User, and deploys. The first run created the service account and the Artifact Registry repository, then Cloud Build refused the build: the default build identity did not have `roles/serviceusage.serviceUsageConsumer`.

## 4. Permissions that unblocked Cloud Build

The default Cloud Build identity is `758329650012-compute@developer.gserviceaccount.com`.

```sh
PROJECT=pakka-516909
COMPUTE="serviceAccount:758329650012-compute@developer.gserviceaccount.com"
BUILD="serviceAccount:758329650012@cloudbuild.gserviceaccount.com"

gcloud projects add-iam-policy-binding "$PROJECT" \
  --member="$COMPUTE" \
  --role=roles/serviceusage.serviceUsageConsumer \
  --quiet

gcloud projects add-iam-policy-binding "$PROJECT" \
  --member="$BUILD" \
  --role=roles/serviceusage.serviceUsageConsumer \
  --quiet

gcloud iam service-accounts add-iam-policy-binding \
  "pakka-runtime@${PROJECT}.iam.gserviceaccount.com" \
  --member="$COMPUTE" \
  --role=roles/iam.serviceAccountUser \
  --project="$PROJECT" \
  --quiet

gcloud builds get-default-service-account --project "$PROJECT"

gcloud iam service-accounts add-iam-policy-binding \
  758329650012-compute@developer.gserviceaccount.com \
  --member="serviceAccount:service-758329650012@gcp-sa-cloudbuild.iam.gserviceaccount.com" \
  --role=roles/iam.serviceAccountUser \
  --project="$PROJECT" \
  --quiet

gcloud projects add-iam-policy-binding "$PROJECT" \
  --member="$COMPUTE" \
  --role=roles/cloudbuild.builds.builder \
  --quiet
```

`get-default-service-account` printed the Compute Engine service account above. The deploy that followed that last grant is the one that succeeded.

## 5. Deploy that went live

Run from the repository root.

```sh
export PATH="$HOME/google-cloud-sdk/bin:$PATH"
PROJECT=pakka-516909
gcloud run deploy pakka-gateway --source . --quiet \
  --project "${PROJECT}" \
  --service-account "pakka-runtime@${PROJECT}.iam.gserviceaccount.com" \
  --region asia-south1 \
  --timeout 3600 \
  --session-affinity \
  --min-instances 1 --max-instances 1 \
  --memory 512Mi \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=${PROJECT},GOOGLE_CLOUD_LOCATION=asia-south1,LIVE_MODEL_ID=gemini-3.8-live"
```

Revision `pakka-gateway-00001-vvp` came up first. After the intro footnote was corrected, the same command published revision `pakka-gateway-00002-ww7`.

A later deploy can use the script, which is the same command with the API and service-account setup in front:

```sh
sh scripts/deploy-cloud-run.sh
```

## 6. Checks that passed

```sh
curl -sS https://pakka-gateway-758329650012.asia-south1.run.app/api/health
curl -sS -o /dev/null -w "%{http_code}\n" https://pakka-gateway-758329650012.asia-south1.run.app/
```

Health returned `ok: true`, `vertex_configured: true`, `adk_installed: false`, `connected: false`, model `gemini-3.8-live`, region `asia-south1`. The console HTML, JavaScript, and CSS returned 200. The intro page and the command center both loaded in a browser.

Minimum instances stays at 1 so the voice socket does not cold-start. That is the credit spend. Set the minimum to 0 when the demo is finished:

```sh
gcloud run services update pakka-gateway \
  --project pakka-516909 \
  --region asia-south1 \
  --min-instances 0
```

## 7. Agent Development Kit

Step 1 was run in the repository virtualenv. Step 2 passed on 6 Dec 2026: `gemini-3.8-live` in `asia-south1` returned `audio=True` in about 3.7 seconds. The log line `Root node probe was cancelled by an external cancellation.` is the probe closing the queue after the first audio chunk. The fallback model was not needed.

Revision `pakka-gateway-00004-z7t` is serving 100 percent of traffic. It includes the ten cases, the Cases list, click-to-speak, the listening orb, and the owner and supervisor live tools. Health reports `adk_installed: true`, `vertex_configured: true`, and `connected: true` for `gemini-3.8-live` in `asia-south1`. The console bundle is `/assets/index-D8b3twkZ.js` and contains the listening and supervisor microphone copy. A confirmed supervisor number is spoken into the open owner session. The typed check still runs the engine. Revision `pakka-gateway-00003-8zz` was the previous live revision.

### Step 1. Install the kit and point it at Vertex

Use the repository virtualenv. Do not put an API key in the browser or in the repo. The login from section 2 already created application default credentials.

```sh
cd /Users/jithujohn/Pakka-VoiceAgent
source .venv/bin/activate
pip install google-adk
python -c "import google.adk; print('adk import ok')"

export GOOGLE_GENAI_USE_VERTEXAI=TRUE
export GOOGLE_GENAI_USE_ENTERPRISE=TRUE
export GOOGLE_CLOUD_PROJECT=pakka-516909
export GOOGLE_CLOUD_LOCATION=asia-south1
export LIVE_MODEL_ID=gemini-3.8-live
```

`GOOGLE_GENAI_USE_VERTEXAI` is the name this service already sets on Cloud Run. Newer ADK builds read `GOOGLE_GENAI_USE_ENTERPRISE` for the same switch. Set both for the probe. The location must be a region, not `global`. `asia-south1` is the region confirmed for `gemini-3.8-live`. Do not use `gemini-3.8-live-extended-thinking`.

Confirm the Cloud Run service account can call Vertex. This grant was already applied:

```sh
gcloud projects add-iam-policy-binding pakka-516909 \
  --member="serviceAccount:pakka-runtime@pakka-516909.iam.gserviceaccount.com" \
  --role=roles/aiplatform.user \
  --quiet
```

### Step 2. Probe `gemini-3.8-live`, then the fallback

The probe is a local process using the credentials from section 2. It opens one live session, sends one text turn, and checks that audio comes back. Save the script as `backend/live/probe_once.py` and run it once.

```python
import asyncio
import os

from google.adk.agents import Agent
from google.adk.agents.live_request_queue import LiveRequestQueue
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

APP = "pakka-probe"
USER = "probe"
SESSION = "once"
MODEL = os.environ.get("LIVE_MODEL_ID", "gemini-3.8-live")


async def main() -> None:
    agent = Agent(
        name="probe",
        model=MODEL,
        instruction="Reply with one short spoken sentence.",
    )
    sessions = InMemorySessionService()
    await sessions.create_session(app_name=APP, user_id=USER, session_id=SESSION)
    runner = Runner(app_name=APP, agent=agent, session_service=sessions)
    queue = LiveRequestQueue()
    config = RunConfig(
        streaming_mode=StreamingMode.BIDI,
        response_modalities=["AUDIO"],
        output_audio_transcription=types.AudioTranscriptionConfig(),
    )
    queue.send_content(types.Content(parts=[types.Part(text="Say hello in one short sentence.")]))

    saw_audio = False
    try:
        async for event in runner.run_live(
            user_id=USER,
            session_id=SESSION,
            live_request_queue=queue,
            run_config=config,
        ):
            blob = getattr(event, "content", None)
            parts = getattr(blob, "parts", None) or []
            for part in parts:
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    saw_audio = True
                    break
            if saw_audio:
                break
    finally:
        queue.close()
    print(f"model={MODEL} audio={saw_audio}")


if __name__ == "__main__":
    asyncio.run(main())
```

```sh
cd /Users/jithujohn/Pakka-VoiceAgent
source .venv/bin/activate
export PYTHONPATH=backend
python backend/live/probe_once.py
```

A pass is `audio=True`. Write that result, the model id, and the region into `docs/spike.md`.

If the session errors or `audio=False`, repeat with the fallback and do not keep the first model:

```sh
export LIVE_MODEL_ID=gemini-live-2.5-flash-native-audio
python backend/live/probe_once.py
```

The passing model is already on Cloud Run:

```sh
gcloud run deploy pakka-gateway --source . --quiet \
  --project pakka-516909 \
  --service-account pakka-runtime@pakka-516909.iam.gserviceaccount.com \
  --region asia-south1 \
  --timeout 3600 \
  --session-affinity \
  --min-instances 1 --max-instances 1 \
  --memory 1Gi \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_GENAI_USE_ENTERPRISE=TRUE,GOOGLE_CLOUD_PROJECT=pakka-516909,GOOGLE_CLOUD_LOCATION=asia-south1,LIVE_MODEL_ID=gemini-3.8-live,PAKKA_LIVE_PROBE=gemini-3.8-live"
```
