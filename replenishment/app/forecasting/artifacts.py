import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from app.forecasting.features import FEATURE_COLUMNS


def save_category_models(directory, models, history, evaluation):
    """Persist full-history category models, including baseline-selected categories."""
    directory = Path(directory)
    directory.parent.mkdir(parents=True, exist_ok=True)
    selected = (evaluation.set_index("category")["selected_model"].to_dict()
                if not evaluation.empty else {})
    latest = history["week_start"].max()
    manifest = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "training_cutoff": latest.date().isoformat(),
        "training_weeks": 104,
        "features": list(FEATURE_COLUMNS),
        "models": []
    }
    # Publish the complete model set together; avoid partial model directories.
    with TemporaryDirectory(dir=directory.parent) as temporary:
        staging = Path(temporary)
        for index, (category, model) in enumerate(sorted(models.items()), 1):
            filename = f"category_{index:02}.txt"
            model.booster_.save_model(str(staging / filename))
            manifest["models"].append({
                "category": category, "file": filename,
                "selected_model": selected.get(category, "seasonal_naive")
            })
        (staging / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
        staging.rename(directory)
    return manifest
