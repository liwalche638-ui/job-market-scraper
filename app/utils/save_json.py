import json
from pathlib import Path
from datetime import datetime


def save_jobs_to_json(jobs: list, source: str):
    """
    Save scraped jobs into data/raw folder.
    """

    Path("data/raw").mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"data/raw/jobs_{source}_{timestamp}.json"

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(jobs, f, ensure_ascii=False, indent=2)

    print(f"💾 Saved to {filename}")