"""Unit tests for the Title 3 DSA Engine."""

import json
import unittest
from pathlib import Path

from dsa.diff_engine import compute_line_diff
from dsa.engine import PlagiarismEngine
from dsa.hashing import compare_token_streams, compute_kgram_hashes
from dsa.history_stack import RevisionHistoryStack, RevisionSnapshot
from dsa.sorting_search import binary_search, binary_search_by_key, pointer_sort
from dsa.tokenizer import normalize_source


class TestDSAEngine(unittest.TestCase):
    def test_normalization_variable_renaming_invariance(self):
        code_a = """
        # Sum numbers
        def total(arr):
            res = 0
            for x in arr:
                res += x
            return res
        """
        code_b = """
        // Different comments and variable names
        def compute(nums):
            acc = 0
            for item in nums:
                acc += item
            return acc
        """
        norm_a = normalize_source(code_a)
        norm_b = normalize_source(code_b)
        self.assertEqual(norm_a.tokens, norm_b.tokens)

    def test_kgram_and_reordered_similarity(self):
        code_a = """
        def alpha(x):
            return x * 2 + 1

        def beta(arr):
            total = 0
            for v in arr:
                total += alpha(v)
            return total
        """
        code_b = """
        def second(items):
            acc = 0
            for elem in items:
                acc += first(elem)
            return acc

        def first(y):
            return y * 2 + 1
        """
        na = normalize_source(code_a)
        nb = normalize_source(code_b)
        metrics = compare_token_streams(na.tokens, nb.tokens, na.normalized_lines, nb.normalized_lines)
        self.assertGreaterEqual(metrics["similarity_pct"], 70.0)
        hashes = compute_kgram_hashes(na.tokens, k=5)
        self.assertGreater(len(hashes), 0)

    def test_pointer_sort_does_not_mutate_source(self):
        records = [
            {"id": "B", "score": 42.0},
            {"id": "A", "score": 91.5},
            {"id": "C", "score": 15.0},
        ]
        snapshot = list(records)
        ptrs = pointer_sort(records, key_fn=lambda r: r["score"], reverse=True)
        self.assertEqual(ptrs, [1, 0, 2])
        self.assertEqual(records, snapshot)

    def test_binary_search_and_by_key(self):
        arr = [10, 20, 35, 50, 80]
        self.assertEqual(binary_search(arr, 35), 2)
        self.assertEqual(binary_search(arr, 99), -1)

        students = [{"id": "UGR/1686/17"}, {"id": "UGR/2880/17"}, {"id": "UGR/7134/17"}]
        self.assertEqual(binary_search_by_key(students, "UGR/2880/17", lambda s: s["id"]), 1)
        self.assertEqual(binary_search_by_key(students, "UGR/0000/17", lambda s: s["id"]), -1)

    def test_lcs_line_diff(self):
        a = ["line 1", "line 2", "line 3"]
        b = ["line 1", "line 2 edited", "line 3", "line 4"]
        diff = compute_line_diff(a, b)
        self.assertEqual(diff["stats"]["equal"], 2)
        self.assertEqual(diff["stats"]["replace"], 1)
        self.assertEqual(diff["stats"]["insert"], 1)

    def test_revision_undo_redo_stack(self):
        init = RevisionSnapshot(1, "v1", "a", "b", 50.0, "10:00:00")
        stack = RevisionHistoryStack(init)
        self.assertFalse(stack.can_undo())
        stack.push_snapshot("v2", "a2", "b2", 80.0)
        self.assertTrue(stack.can_undo())
        self.assertFalse(stack.can_redo())

        undone = stack.undo()
        self.assertEqual(undone.version_id, 1)
        self.assertTrue(stack.can_redo())

        redone = stack.redo()
        self.assertEqual(redone.version_id, 2)

    def test_full_engine_with_sample_dataset(self):
        sample_path = Path(__file__).resolve().parent.parent / "sample_submissions" / "submissions.json"
        with sample_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        engine = PlagiarismEngine()
        engine.load_submissions(data)
        ranked = engine.get_ranked_reports(sort_by="similarity", order="desc", query="Amanuel Getachew")
        self.assertEqual(ranked["summary"]["exact_match"], "Amanuel Getachew")
        self.assertGreater(len(ranked["reports"]), 0)
        self.assertGreaterEqual(ranked["reports"][0]["similarity_pct"], 75.0)


if __name__ == "__main__":
    unittest.main()
