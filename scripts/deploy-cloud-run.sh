#!/bin/sh
# One Cloud Run service: the API and the console. The console is static, so a
# second host would only add a login and an origin. The always-on instance is
# the cost, because the voice socket needs session affinity and no cold start.
set -eu
PROJECT="${PROJECT:-pakka-516909}"
REGION="${REGION:-asia-south1}"
MODEL_REGION="${MODEL_REGION:-asia-south1}"
MODEL="${LIVE_MODEL_ID:-gemini-3.8-live}"
ACCOUNT="pakka-runtime@${PROJECT}.iam.gserviceaccount.com"

gcloud config set project "${PROJECT}"
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  aiplatform.googleapis.com \
  --project "${PROJECT}"

gcloud iam service-accounts create pakka-runtime \
  --project "${PROJECT}" \
  --display-name "Pakka runtime" \
  || true
gcloud projects add-iam-policy-binding "${PROJECT}" \
  --member "serviceAccount:${ACCOUNT}" \
  --role roles/aiplatform.user \
  --quiet

gcloud run deploy pakka-gateway --source . --quiet \
  --project "${PROJECT}" \
  --service-account "${ACCOUNT}" \
  --region "${REGION}" \
  --timeout 3600 \
  --session-affinity \
  --min-instances 1 --max-instances 1 \
  --memory 1Gi \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_GENAI_USE_ENTERPRISE=TRUE,GOOGLE_CLOUD_PROJECT=${PROJECT},GOOGLE_CLOUD_LOCATION=${MODEL_REGION},LIVE_MODEL_ID=${MODEL},PAKKA_LIVE_PROBE=${MODEL}"
