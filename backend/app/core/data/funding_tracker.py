from typing import Dict, List


class FundingTracker:
    """Placeholder funding and liquidations tracker for Sprint 13 setup."""

    def __init__(self) -> None:
        self.records: List[Dict[str, float]] = []

    def record(self, payload: Dict[str, float]) -> None:
        self.records.append(payload)

    def latest(self) -> Dict[str, float] | None:
        return self.records[-1] if self.records else None
