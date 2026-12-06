"""Gemini Live bridge.

A live session opens only after the spoken probe recorded in docs/spike.md.
Typed checks still go through the local driver.
"""

from __future__ import annotations

import asyncio
import base64
import os
import re
from collections.abc import Awaitable, Callable

PASSED_PROBE = "gemini-3.8-live"

Emit = Callable[[dict], Awaitable[None]]


class LiveUnavailable(RuntimeError):
    """Raised when the live model cannot be opened. Callers fall back to the driver."""


def live_status() -> dict:
    try:
        import google.adk  # noqa: F401
        adk = True
    except ImportError:
        adk = False
    vertex = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "").lower() in {"1", "true", "yes"}
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    model = os.environ.get("LIVE_MODEL_ID", "")
    ready = adk and vertex and bool(project) and os.environ.get("PAKKA_LIVE_PROBE") == PASSED_PROBE and model == PASSED_PROBE
    return {
        "adk_installed": adk,
        "vertex_configured": vertex and bool(project),
        "connected": ready,
        "model": model,
        "region": os.environ.get("GOOGLE_CLOUD_LOCATION", ""),
    }


def open_live_session():
    """Guard used by tests. A real socket uses LiveCall.open."""
    status = live_status()
    if not status["adk_installed"] or not status["vertex_configured"]:
        raise LiveUnavailable(
            "Gemini Live is not configured. The local driver is serving this session."
        )
    raise LiveUnavailable(
        "ADK is installed but the Phase 1 probes have not passed, so the live session stays closed."
    )


class LiveCall:
    """One owner socket's live session. Audio in is 16 kHz PCM16. Audio out is PCM16."""

    def __init__(self) -> None:
        self._queue = None
        self._task: asyncio.Task | None = None
        self._started = asyncio.Event()
        self._failed = ""
        self._emit: Emit | None = None
        self._heard: dict[str, str] = {}
        self.resume_handle: str | None = None
        self.last_usage: dict | None = None
        self.speaker = "owner"
        self.echo = ""

    @classmethod
    async def open(
        cls,
        instruction: str,
        tools: list | None = None,
        resume_handle: str | None = None,
        speaker: str = "owner",
    ) -> "LiveCall":
        if not live_status()["connected"]:
            raise LiveUnavailable("The spoken probe is not recorded for this model.")
        call = cls()
        call.resume_handle = resume_handle
        call.speaker = speaker
        call._task = asyncio.create_task(call._run(instruction, tools or []))
        await asyncio.wait_for(call._started.wait(), timeout=25)
        await asyncio.sleep(1)
        if call._failed:
            await call.close()
            raise LiveUnavailable(call._failed)
        return call

    def send_pcm(self, payload: bytes) -> None:
        if self._queue is None or not payload:
            return
        from google.genai import types
        self._queue.send_realtime(types.Blob(mime_type="audio/pcm;rate=16000", data=payload))

    def end_utterance(self) -> None:
        if self._queue is not None:
            self._queue.send_audio_stream_end()

    def speak(self, text: str) -> None:
        spoken = text.strip()
        if not spoken or spoken == self.echo:
            return
        self.echo = spoken
        if self._queue is None:
            return
        from google.genai import types
        self._queue.send_content(types.Content(
            role="user",
            parts=[types.Part(text=f"Say this sentence to the owner and add nothing: {spoken}")],
        ))

    def is_echo(self, text: str) -> bool:
        """True when this caption is the sentence we just asked the model to say."""
        heard = _fold(text)
        if not heard:
            return False
        if heard.startswith("say this sentence"):
            return True
        echo = _fold(self.echo)
        if not echo:
            return False
        return heard == echo or echo in heard or (len(heard) > 20 and heard in echo)

    def set_emit(self, emit: Emit) -> None:
        self._emit = emit

    async def close(self) -> None:
        if self._queue is not None:
            self._queue.close()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _run(self, instruction: str, tools: list) -> None:
        from google.adk.agents import Agent
        from google.adk.agents.live_request_queue import LiveRequestQueue
        from google.adk.agents.run_config import RunConfig, StreamingMode
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai import types

        model = os.environ["LIVE_MODEL_ID"]
        agent = Agent(name="pakka_owner", model=model, instruction=instruction, tools=tools)
        sessions = InMemorySessionService()
        await sessions.create_session(app_name="pakka", user_id=self.speaker, session_id="live")
        runner = Runner(app_name="pakka", agent=agent, session_service=sessions)
        self._queue = LiveRequestQueue()
        config = RunConfig(
            streaming_mode=StreamingMode.BIDI,
            response_modalities=["AUDIO"],
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            session_resumption=types.SessionResumptionConfig(handle=self.resume_handle),
        )
        try:
            stream = runner.run_live(
                user_id=self.speaker,
                session_id="live",
                live_request_queue=self._queue,
                run_config=config,
            )
            self._started.set()
            async for event in stream:
                await self._on_event(event)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 — the socket reports the failure and keeps the typed path
            self._failed = f"{type(exc).__name__}: {exc}"
            self._started.set()
            if self._emit is not None:
                await self._emit({"type": "hello", "live": False, "model": model})

    async def _on_event(self, event: object) -> None:
        usage = getattr(event, "usage_metadata", None)
        if usage is not None:
            self.last_usage = {
                "tokens_in": getattr(usage, "prompt_token_count", None),
                "tokens_out": getattr(usage, "candidates_token_count", None) or getattr(usage, "response_token_count", None),
            }
        update = getattr(event, "live_session_resumption_update", None)
        handle = getattr(update, "new_handle", None) if update is not None else None
        if handle:
            self.resume_handle = handle
        if self._emit is None:
            return
        content = getattr(event, "content", None)
        for part in getattr(content, "parts", None) or []:
            inline = getattr(part, "inline_data", None)
            data = getattr(inline, "data", None)
            if not data:
                continue
            mime = getattr(inline, "mime_type", "") or ""
            if not mime.startswith("audio/"):
                continue
            await self._emit({
                "type": "audio",
                "rate": _rate(mime),
                "pcm": base64.b64encode(data).decode("ascii"),
            })
        for who, transcription in (
            (self.speaker, getattr(event, "input_transcription", None)),
            ("agent", getattr(event, "output_transcription", None)),
        ):
            text = (getattr(transcription, "text", None) or "").strip()
            if not text or text == self._heard.get(who):
                continue
            self._heard[who] = text
            await self._emit({
                "type": "caption",
                "who": who,
                "text": text,
                "finished": bool(getattr(transcription, "finished", False)),
            })
        if self.last_usage is not None:
            await self._emit({"type": "usage", **self.last_usage})
            self.last_usage = None


def _fold(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split())


def _rate(mime: str) -> int:
    for bit in mime.split(";"):
        piece = bit.strip()
        if piece.startswith("rate="):
            try:
                return int(piece.split("=", 1)[1])
            except ValueError:
                return 24000
    return 24000
