"""Mix factory noise under a speech clip at a target SNR.

scale = (rms(speech) / rms(noise)) / 10 ** (snr_db / 20)
"""

from __future__ import annotations

import math


def rms(samples: list[float]) -> float:
    if not samples:
        raise ValueError("empty audio")
    return math.sqrt(sum(sample * sample for sample in samples) / len(samples))


def mix(speech: list[float], noise: list[float], snr_db: float) -> list[float]:
    if not speech or not noise:
        raise ValueError("empty audio")
    scale = (rms(speech) / rms(noise)) / (10 ** (snr_db / 20))
    length = min(len(speech), len(noise))
    return [speech[index] + noise[index] * scale for index in range(length)]
