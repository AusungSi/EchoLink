"""Stable JSON contracts for the workflow boundary."""
from dataclasses import dataclass, field
from typing import Any


JOB_KINDS = {"extraction", "analysis", "report", "export"}
JOB_STATES = {"queued", "running", "waiting_roi", "saving", "syncing", "completed", "failed", "cancelled"}


@dataclass(frozen=True)
class JobSnapshot:
    id: str
    dataset_id: str
    kind: str
    method: str = ""
    status: str = "queued"
    progress: int = 0
    artifacts: list[str] = field(default_factory=list)
    error: str = ""
    source_job: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "dataset_id": self.dataset_id, "kind": self.kind,
            "method": self.method, "status": self.status, "progress": self.progress,
            "artifacts": list(self.artifacts), "error": self.error, "source_job": self.source_job,
        }
