"""R-07: the model-or-baseline decision for each category is written to a log file."""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Mapping, Optional


class DecisionLog:
    """One JSON object per line (JSON Lines), appended with `with open(..., "a")`."""

    def __init__(self, path):
        self._path = Path(path)

    def record(self, report: Mapping[str, dict], run_at: Optional[datetime] = None) -> int:
        run_at = run_at or datetime.now(timezone.utc)
        lines = [
            json.dumps({
                "run_at": run_at.isoformat(),
                "category": category,
                "baseline_wape": result["baseline_wape"],
                "model_wape": result["model_wape"],
                "accepted": result["accepted"],
                "used": f"lgbm_{category}" if result["accepted"] else "baseline",
            })
            for category, result in sorted(report.items())
        ]
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._path, "a", encoding="utf-8") as f:       # closes even if a write fails
            for line in lines:
                f.write(line + "\n")
        return len(lines)

    def read(self) -> List[dict]:
        if not self._path.exists():
            return []
        with open(self._path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
