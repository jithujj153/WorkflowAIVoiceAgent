from fastapi.testclient import TestClient

from app import app, limiter, origin_allowed
from live.audio import pcm16_duration_ms
from live.session import LiveUnavailable, open_live_session

client = TestClient(app)


def _guest() -> str:
    return client.post("/api/guest").json()["token"]


def test_replay_finishes_case_4_and_guests_stay_apart() -> None:
    first = _guest()
    second = _guest()
    played = client.post("/api/replay", params={"token": first})
    assert played.status_code == 200, played.text
    body = played.json()
    assert body["live"] is False
    assert body["case"]["grade"]["supported"] == 5980
    assert body["case"]["grade"]["unsupported"] == 220
    assert body["case"]["presentation"]["verdict"].startswith("Friday: not pakka")
    keys = [row["idempotency_key"] for row in body["case"]["actions"]]
    assert any(key.endswith("/1") for key in keys)
    other = client.get("/api/cases/GUP-4471", params={"token": second}).json()
    assert other["grade"] is None
    reset = client.post("/api/reset", params={"token": first})
    assert reset.status_code == 200
    cleared = client.get("/api/cases/GUP-4471", params={"token": first}).json()
    assert cleared["grade"] is None
    assert client.get("/api/cases/GUP-4471", params={"token": second}).json()["grade"] is None


def test_owner_socket_asks_which_gupta_order() -> None:
    token = _guest()
    with client.websocket_connect(f"/ws/GUP-4471/owner?token={token}") as ws:
        hello = ws.receive_json()
        assert hello["type"] == "hello"
        assert hello["live"] is False
        ws.send_json({"type": "text", "text": "Gupta ji ka order"})
        seen = []
        while True:
            message = ws.receive_json()
            if message["type"] == "turn_done":
                assert message["ok"] is True
                break
            seen.append(message)
        speech = " ".join(
            event.get("result", {}).get("text", "")
            for event in seen
            if event.get("type") == "transcript"
        )
        assert "Do orders" in speech


def test_rate_limit_and_session_cap() -> None:
    previous = (limiter.per_minute, limiter.session_s)
    token = "cap-test"
    try:
        limiter.per_minute = 1
        limiter.session_s = 900
        limiter.started.pop(token, None)
        limiter.buckets.pop(token, None)
        assert limiter.allow(token, now=1_000) is None
        assert limiter.allow(token, now=1_001) == "rate"
        limiter.session_s = 10
        limiter.started[token] = 0
        assert limiter.allow(token, now=11) == "session_cap"
    finally:
        limiter.per_minute, limiter.session_s = previous
        limiter.started.pop(token, None)
        limiter.buckets.pop(token, None)


def test_eval_report_does_not_claim_a_voice_score() -> None:
    report = client.get("/api/eval").json()
    assert report["voice"] == "not_run"
    assert "20/20" not in report["headline"]
    assert report["engine_passed"] == report["engine_total"]
    assert report["text_passed"] == report["text_total"]
    assert report["benchmark"]["recorded"] is False
    case_5 = next(row for row in report["cases"] if row["id"] == 5)
    assert case_5["engine"]["passed"] is True
    assert report["cost_inr"] is None
    proof = client.get("/api/proof").json()
    assert proof["live"]["connected"] is False
    assert proof["cost_inr"] is None


def test_same_host_origin_is_allowed() -> None:
    service = "pakka-gateway-abc.asia-south1.run.app"
    assert origin_allowed(f"https://{service}", service)
    assert not origin_allowed("https://evil.example", service)


def test_audio_duration_and_live_stays_closed() -> None:
    assert pcm16_duration_ms(32000, 16000) == 1000
    try:
        open_live_session()
    except LiveUnavailable:
        return
    raise AssertionError("live session opened without a passed probe")
