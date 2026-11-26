
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_FILE = ROOT / "runs.jsonl"


def log_run(data):
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **data
    }

    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(
            json.dumps(entry, ensure_ascii=False) + "\n"
        )
