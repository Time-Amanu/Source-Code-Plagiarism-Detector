"""
Plagiarism Detection & Structural Diff Engine Coordinator.

Combines normalization/tokenization, K-gram rolling hash comparison,
Pointer Sort, Binary Search, LCS Line Diff, and Revision History Stacks.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Dict, List, Optional

from dsa.diff_engine import compute_line_diff
from dsa.hashing import compare_token_streams
from dsa.history_stack import RevisionHistoryStack, RevisionSnapshot
from dsa.sorting_search import binary_search_by_key, pointer_sort
from dsa.tokenizer import NormalizedCode, normalize_source


@dataclass
class Submission:
    """Represents a single source code submission."""
    author: str
    filename: str
    language: str
    submitted_at: str
    code: str
    normalized: NormalizedCode


@dataclass
class ComparisonReport:
    """Pairwise comparison report stored in memory; sorted via Pointer Sort."""
    pair_id: str
    left_idx: int
    right_idx: int
    left_author: str
    right_author: str
    left_file: str
    right_file: str
    latest_timestamp: str
    similarity_pct: float
    kgram_pct: float
    structural_pct: float
    overlapping_lines: int
    matched_fingerprints: int
    total_fingerprints: int


class PlagiarismEngine:
    """Stateful engine managing submissions, pairwise reports, and revision stacks."""

    def __init__(self) -> None:
        self.submissions: List[Submission] = []
        self.sorted_submissions: List[Submission] = []
        self.reports: List[ComparisonReport] = []
        self.history_stacks: Dict[str, RevisionHistoryStack] = {}
        self.last_scan_ms: float = 0.0

    def load_submissions(self, raw_items: List[Dict[str, str]]) -> None:
        """Load, normalize, and analyze a batch of submissions."""
        t0 = time.perf_counter()
        self.submissions = []
        for item in raw_items:
            norm = normalize_source(item["code"], canonicalize_vars=True)
            self.submissions.append(
                Submission(
                    author=item["author"],
                    filename=item["filename"],
                    language=item.get("language", "python"),
                    submitted_at=item.get("submitted_at", "2026-12-12 09:00"),
                    code=item["code"],
                    normalized=norm,
                )
            )

        # Maintain an array sorted by author name for O(log n) Binary Search lookups
        ptrs = pointer_sort(self.submissions, key_fn=lambda s: s.author.upper(), reverse=False)
        self.sorted_submissions = [self.submissions[i] for i in ptrs]

        self._rebuild_reports()
        self.last_scan_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    def add_submission(self, item: Dict[str, str]) -> None:
        """Add or update a submission and re-run pairwise analysis."""
        t0 = time.perf_counter()
        norm = normalize_source(item["code"], canonicalize_vars=True)
        new_sub = Submission(
            author=item["author"],
            filename=item["filename"],
            language=item.get("language", "python"),
            submitted_at=item.get("submitted_at", "2026-12-12 12:00"),
            code=item["code"],
            normalized=norm,
        )

        replaced = False
        for i, existing in enumerate(self.submissions):
            if existing.author == new_sub.author and existing.filename == new_sub.filename:
                self.submissions[i] = new_sub
                replaced = True
                break
        if not replaced:
            self.submissions.append(new_sub)

        ptrs = pointer_sort(self.submissions, key_fn=lambda s: s.author.upper(), reverse=False)
        self.sorted_submissions = [self.submissions[i] for i in ptrs]

        self._rebuild_reports()
        self.last_scan_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    def _rebuild_reports(self) -> None:
        """Compute pairwise similarity reports across all submissions."""
        self.reports = []
        n = len(self.submissions)
        for i in range(n):
            for j in range(i + 1, n):
                sub_a = self.submissions[i]
                sub_b = self.submissions[j]
                metrics = compare_token_streams(
                    sub_a.normalized.tokens,
                    sub_b.normalized.tokens,
                    sub_a.normalized.normalized_lines,
                    sub_b.normalized.normalized_lines,
                )
                pair_id = f"{i}__{j}"
                latest_ts = max(sub_a.submitted_at, sub_b.submitted_at)
                report = ComparisonReport(
                    pair_id=pair_id,
                    left_idx=i,
                    right_idx=j,
                    left_author=sub_a.author,
                    right_author=sub_b.author,
                    left_file=sub_a.filename,
                    right_file=sub_b.filename,
                    latest_timestamp=latest_ts,
                    similarity_pct=float(metrics["similarity_pct"]),
                    kgram_pct=float(metrics["kgram_pct"]),
                    structural_pct=float(metrics["structural_pct"]),
                    overlapping_lines=int(metrics["overlapping_lines"]),
                    matched_fingerprints=int(metrics["matched_fingerprints"]),
                    total_fingerprints=int(metrics["total_fingerprints"]),
                )
                self.reports.append(report)

                if pair_id not in self.history_stacks:
                    initial = RevisionSnapshot(
                        version_id=1,
                        label="Initial Scan",
                        left_code=sub_a.code,
                        right_code=sub_b.code,
                        similarity_pct=report.similarity_pct,
                        timestamp=latest_ts,
                    )
                    self.history_stacks[pair_id] = RevisionHistoryStack(initial)

    def get_ranked_reports(
        self,
        sort_by: str = "similarity",
        order: str = "desc",
        query: str = "",
        min_similarity: float = 0.0,
    ) -> Dict[str, object]:
        """
        Return reports sorted via Pointer Sort (without copying buffers) and
        filtered by author/filename or similarity threshold.
        """
        reverse = order.lower() == "desc"
        if sort_by == "lines":
            key_fn = lambda r: r.overlapping_lines
        elif sort_by == "timestamp":
            key_fn = lambda r: r.latest_timestamp
        else:
            key_fn = lambda r: r.similarity_pct

        sorted_indices = pointer_sort(self.reports, key_fn=key_fn, reverse=reverse)

        query_upper = query.strip().upper()
        exact_author_match: Optional[str] = None
        if query_upper:
            idx = binary_search_by_key(
                self.sorted_submissions,
                query_upper,
                key_fn=lambda s: s.author.upper(),
            )
            if idx != -1:
                exact_author_match = self.sorted_submissions[idx].author

        items: List[Dict[str, object]] = []
        for ptr in sorted_indices:
            r = self.reports[ptr]
            if r.similarity_pct < min_similarity:
                continue
            if query_upper:
                haystack = f"{r.left_author} {r.right_author} {r.left_file} {r.right_file}".upper()
                if query_upper not in haystack:
                    continue

            risk = "high" if r.similarity_pct >= 75.0 else ("medium" if r.similarity_pct >= 40.0 else "low")
            items.append({
                "pair_id": r.pair_id,
                "left_author": r.left_author,
                "right_author": r.right_author,
                "left_file": r.left_file,
                "right_file": r.right_file,
                "latest_timestamp": r.latest_timestamp,
                "similarity_pct": r.similarity_pct,
                "kgram_pct": r.kgram_pct,
                "structural_pct": r.structural_pct,
                "overlapping_lines": r.overlapping_lines,
                "matched_fingerprints": r.matched_fingerprints,
                "total_fingerprints": r.total_fingerprints,
                "risk": risk,
            })

        high_risk_count = sum(1 for r in self.reports if r.similarity_pct >= 75.0)
        avg_sim = round(
            sum(r.similarity_pct for r in self.reports) / len(self.reports), 1
        ) if self.reports else 0.0

        return {
            "summary": {
                "total_submissions": len(self.submissions),
                "total_pairs": len(self.reports),
                "high_risk_pairs": high_risk_count,
                "avg_similarity": avg_sim,
                "scan_time_ms": self.last_scan_ms,
                "exact_match": exact_author_match,
            },
            "reports": items,
        }

    def get_pair_detail(self, pair_id: str, mode: str = "raw") -> Optional[Dict[str, object]]:
        """Return side-by-side LCS diff, normalized tokens, and revision stack for a pair."""
        report = next((r for r in self.reports if r.pair_id == pair_id), None)
        if report is None:
            return None

        stack = self.history_stacks[pair_id]
        snap = stack.current()
        assert snap is not None

        left_code = snap.left_code
        right_code = snap.right_code

        norm_a = normalize_source(left_code, canonicalize_vars=True)
        norm_b = normalize_source(right_code, canonicalize_vars=True)
        metrics = compare_token_streams(
            norm_a.tokens,
            norm_b.tokens,
            norm_a.normalized_lines,
            norm_b.normalized_lines,
        )

        if mode == "normalized":
            diff = compute_line_diff(norm_a.normalized_lines, norm_b.normalized_lines)
        else:
            diff = compute_line_diff(left_code.splitlines(), right_code.splitlines())

        return {
            "pair_id": pair_id,
            "left_author": report.left_author,
            "right_author": report.right_author,
            "left_file": report.left_file,
            "right_file": report.right_file,
            "mode": mode,
            "metrics": metrics,
            "diff": diff,
            "left_code": left_code,
            "right_code": right_code,
            "left_var_map": norm_a.identifier_map,
            "right_var_map": norm_b.identifier_map,
            "history": stack.state_dict(),
        }

    def push_revision(self, pair_id: str, label: str, left_code: str, right_code: str) -> Optional[Dict[str, object]]:
        """Save a new edit snapshot to the pair's Undo stack and return updated detail."""
        if pair_id not in self.history_stacks:
            return None
        norm_a = normalize_source(left_code, canonicalize_vars=True)
        norm_b = normalize_source(right_code, canonicalize_vars=True)
        metrics = compare_token_streams(
            norm_a.tokens,
            norm_b.tokens,
            norm_a.normalized_lines,
            norm_b.normalized_lines,
        )
        self.history_stacks[pair_id].push_snapshot(
            label=label or "Manual Edit",
            left_code=left_code,
            right_code=right_code,
            similarity_pct=float(metrics["similarity_pct"]),
        )
        return self.get_pair_detail(pair_id, mode="raw")

    def step_revision(self, pair_id: str, direction: str, mode: str = "raw") -> Optional[Dict[str, object]]:
        """Step backward (undo) or forward (redo) in the pair's revision history."""
        stack = self.history_stacks.get(pair_id)
        if stack is None:
            return None
        if direction == "undo":
            stack.undo()
        elif direction == "redo":
            stack.redo()
        return self.get_pair_detail(pair_id, mode=mode)
