"""PCM framing for the browser loop. Input is 16 kHz, playback is 24 kHz."""

from __future__ import annotations

INPUT_RATE = 16000
OUTPUT_RATE = 24000


def pcm16_duration_ms(byte_count: int, rate: int) -> float:
    if rate <= 0 or byte_count < 0:
        raise ValueError("bad audio frame")
    samples = byte_count / 2
    return samples / rate * 1000
