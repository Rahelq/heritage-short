
import json
from pathlib import Path
from jsonschema import validate

ROOT = Path(__file__).resolve().parents[1]


def load_storyboard(path=None):
    path = Path(path) if path else ROOT / "storyboard.json"

    schema_path = ROOT / "schema" / "storyboard.schema.json"

    with path.open(encoding="utf-8") as f:
        storyboard = json.load(f)

    with schema_path.open(encoding="utf-8") as f:
        schema = json.load(f)

    validate(instance=storyboard, schema=schema)

    shots = storyboard["shots"]

    ids = [shot["id"] for shot in shots]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate shot IDs found.")

    duration = sum(shot["duration"] for shot in shots)

    if abs(duration - storyboard["target_duration_seconds"]) > 0.01:
        raise ValueError(
            f"Shot durations total {duration}s, "
            f"but target is "
            f"{storyboard['target_duration_seconds']}s."
        )

    if not shots[-1].get("end_card"):
        raise ValueError("The final shot requires an AI end card.")

    print(f"Storyboard validated: {len(shots)} shots")
    print(f"Planned duration: {duration} seconds")

    return storyboard


if __name__ == "__main__":
    load_storyboard()
