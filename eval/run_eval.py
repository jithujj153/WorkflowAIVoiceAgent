"""Write the measured results. Voice cells are left unmeasured."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from agent.report import verification_report  # noqa: E402


def main() -> None:
    report = verification_report()
    out = ROOT / "docs" / "eval_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    print(
        f"engine {report['engine_passed']}/{report['engine_total']}, "
        f"text {report['text_passed']}/{report['text_total']}, voice not run"
    )
    print(out)


if __name__ == "__main__":
    main()
