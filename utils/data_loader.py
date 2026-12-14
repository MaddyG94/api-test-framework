import csv
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_data(dataset: str, filename: str) -> list[dict]:
    """Load rows from data/<dataset>/<filename>. Supports .json and .csv."""
    path = DATA_DIR / dataset / filename
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    if path.suffix == ".csv":
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    raise ValueError(f"Unsupported data file type: {path.suffix}")
