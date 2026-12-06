"""Stream frozen WAVs through the live WebSocket. Refuses to invent a score."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="eval/audio/test")
    parser.add_argument("--snr", default="clean,15,5,0")
    parser.add_argument("--out", default="docs/benchmark.csv")
    args = parser.parse_args()
    folder = Path(args.set)
    wavs = sorted(folder.glob("*.wav")) if folder.exists() else []
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not wavs:
        out.write_text(
            "condition,first_pass_exact,after_one_correction,reask_rate,wrong_values_committed,median_ms,p95_ms\n"
            "# not recorded: eval/audio/test has no frozen utterances\n"
        )
        print(f"No frozen utterances in {folder}. Benchmark not run. Wrote {out}.")
        return 0
    print(f"{len(wavs)} utterances found. Live replay is not executed until the Phase 1 probe passes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
