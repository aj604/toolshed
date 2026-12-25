"""Settings, read from haul.json in the state folder."""
import json
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass
class Config:
    attempts: int = 4
    backoff_s: float = 2.0
    chunk_kb: int = 256
    limit_kbps: int = 0
    keep_reports: int = 30


def load(state):
    path = Path(state) / "haul.json"
    given = json.loads(path.read_text()) if path.exists() else {}
    known = {f.name for f in fields(Config)}
    unknown = sorted(set(given) - known)
    if unknown:
        raise ValueError(f"unknown setting {unknown[0]}")
    return Config(**given)
