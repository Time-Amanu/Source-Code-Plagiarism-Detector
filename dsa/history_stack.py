"""
Revision History & Two-Stack Undo/Redo Manager.

Tracks sequential edits across document versions and allows users to step
backward (Undo) or forward (Redo) through code comparison snapshots in O(1) time.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional


@dataclass
class RevisionSnapshot:
    """Single immutable snapshot of a document comparison pair."""
    version_id: int
    label: str
    left_code: str
    right_code: str
    similarity_pct: float
    timestamp: str


class RevisionHistoryStack:
    """
    Two-Stack Undo/Redo structure:
      - undo_stack: past states (top is the current active snapshot)
      - redo_stack: states popped by undo, cleared whenever a new edit is pushed
    """

    def __init__(self, initial_snapshot: Optional[RevisionSnapshot] = None) -> None:
        self._undo_stack: List[RevisionSnapshot] = []
        self._redo_stack: List[RevisionSnapshot] = []
        self._next_version = 1
        if initial_snapshot is not None:
            self._undo_stack.append(initial_snapshot)
            self._next_version = initial_snapshot.version_id + 1

    def push_snapshot(
        self,
        label: str,
        left_code: str,
        right_code: str,
        similarity_pct: float,
    ) -> RevisionSnapshot:
        """Push a new snapshot onto the undo stack and clear the redo stack."""
        snap = RevisionSnapshot(
            version_id=self._next_version,
            label=label,
            left_code=left_code,
            right_code=right_code,
            similarity_pct=similarity_pct,
            timestamp=datetime.now(timezone.utc).strftime("%H:%M:%S"),
        )
        self._next_version += 1
        self._undo_stack.append(snap)
        self._redo_stack.clear()
        return snap

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 1

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def undo(self) -> Optional[RevisionSnapshot]:
        """Step backward one snapshot if possible."""
        if not self.can_undo():
            return self.current()
        popped = self._undo_stack.pop()
        self._redo_stack.append(popped)
        return self.current()

    def redo(self) -> Optional[RevisionSnapshot]:
        """Step forward one snapshot if possible."""
        if not self.can_redo():
            return self.current()
        restored = self._redo_stack.pop()
        self._undo_stack.append(restored)
        return restored

    def current(self) -> Optional[RevisionSnapshot]:
        return self._undo_stack[-1] if self._undo_stack else None

    def state_dict(self) -> Dict[str, object]:
        """Serialize current state and stack depths for the UI."""
        cur = self.current()
        return {
            "current": asdict(cur) if cur else None,
            "can_undo": self.can_undo(),
            "can_redo": self.can_redo(),
            "undo_depth": len(self._undo_stack),
            "redo_depth": len(self._redo_stack),
            "timeline": [
                {"version_id": s.version_id, "label": s.label, "similarity_pct": s.similarity_pct, "timestamp": s.timestamp}
                for s in self._undo_stack
            ],
        }
