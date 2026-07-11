from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


class DatabaseManager:
    def __init__(self, path: str = "data/predictions.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.records: List[Dict[str, Any]] = []

    def save(self, payload: Dict[str, Any]) -> None:
        self.records.append(payload)
        self.path.write_text(json.dumps(self.records, indent=2, ensure_ascii=False), encoding="utf-8")

    def load(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))
