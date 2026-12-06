"""Frozen prototype constants. Change them here, not in the engine."""

from __future__ import annotations

PART_WEIGHT_G = 12
WASTE_PCT = 0.04
GRAMS_PER_PART = PART_WEIGHT_G * (1 + WASTE_PCT)  # 12.48

NEAR_LIMIT = 0.97
COUNT_TOLERANCE = 0
OVERTIME_CAP_H = 2
PLAN_EXPIRY_S = 120
UNDO_WINDOW_S = 300
RING_ATTEMPTS = 2
RING_ATTEMPT_S = 60
DEDUPE_WINDOW_S = 600
BAG_KG = 25

# Session guard for an open demo link. Not a substitute for IAM.
GUEST_MESSAGES_PER_MIN = 60
GUEST_SESSION_S = 15 * 60

LIVE_MODEL_ID = "gemini-3.8-live"
LIVE_MODEL_FALLBACK = "gemini-live-2.5-flash-native-audio"
# Region that serves the Live model is unconfirmed until the Phase 1 probe.
CLOUD_RUN_REGION = "asia-south1"
MODEL_REGION = ""

DEMO_ORDER_ID = "O-1042"
DEMO_CASE_ID = "GUP-4471"
