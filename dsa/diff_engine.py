"""
Line-by-Line Visual Diff Generation via Longest Common Subsequence (LCS) DP.

Computes an exact alignment between two document versions (side-by-side),
classifying every line as:
  - 'equal'   : unchanged in both versions
  - 'delete'  : present in left (A), removed in right (B)
  - 'insert'  : added in right (B)
  - 'replace' : paired deletion + insertion on adjacent lines (modification)
"""

from __future__ import annotations

from typing import Dict, List


def compute_line_diff(lines_a: List[str], lines_b: List[str]) -> Dict[str, object]:
    """
    Compute side-by-side line diff using a bottom-up LCS dynamic programming table.
    Returns structured diff rows plus summary counts.
    """
    m = len(lines_a)
    n = len(lines_b)

    # DP table: dp[i][j] = LCS length of lines_a[i:] and lines_b[j:]
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if lines_a[i] == lines_b[j]:
                dp[i][j] = 1 + dp[i + 1][j + 1]
            else:
                dp[i][j] = dp[i + 1][j] if dp[i + 1][j] >= dp[i][j + 1] else dp[i][j + 1]

    # Backtrack to build raw edit script
    raw_ops: List[Dict[str, object]] = []
    i = 0
    j = 0
    while i < m and j < n:
        if lines_a[i] == lines_b[j]:
            raw_ops.append({
                "type": "equal",
                "left_line": i + 1,
                "right_line": j + 1,
                "left_text": lines_a[i],
                "right_text": lines_b[j],
            })
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            raw_ops.append({
                "type": "delete",
                "left_line": i + 1,
                "right_line": None,
                "left_text": lines_a[i],
                "right_text": "",
            })
            i += 1
        else:
            raw_ops.append({
                "type": "insert",
                "left_line": None,
                "right_line": j + 1,
                "left_text": "",
                "right_text": lines_b[j],
            })
            j += 1

    while i < m:
        raw_ops.append({
            "type": "delete",
            "left_line": i + 1,
            "right_line": None,
            "left_text": lines_a[i],
            "right_text": "",
        })
        i += 1

    while j < n:
        raw_ops.append({
            "type": "insert",
            "left_line": None,
            "right_line": j + 1,
            "left_text": "",
            "right_text": lines_b[j],
        })
        j += 1

    # Pair adjacent delete + insert runs into side-by-side 'replace' rows for clean UI
    rows: List[Dict[str, object]] = []
    idx = 0
    counts = {"equal": 0, "insert": 0, "delete": 0, "replace": 0}

    while idx < len(raw_ops):
        op = raw_ops[idx]
        if op["type"] == "equal":
            rows.append(op)
            counts["equal"] += 1
            idx += 1
            continue

        deletes: List[Dict[str, object]] = []
        inserts: List[Dict[str, object]] = []
        while idx < len(raw_ops) and raw_ops[idx]["type"] in ("delete", "insert"):
            if raw_ops[idx]["type"] == "delete":
                deletes.append(raw_ops[idx])
            else:
                inserts.append(raw_ops[idx])
            idx += 1

        paired = min(len(deletes), len(inserts))
        for k in range(paired):
            rows.append({
                "type": "replace",
                "left_line": deletes[k]["left_line"],
                "right_line": inserts[k]["right_line"],
                "left_text": deletes[k]["left_text"],
                "right_text": inserts[k]["right_text"],
            })
            counts["replace"] += 1

        for k in range(paired, len(deletes)):
            rows.append(deletes[k])
            counts["delete"] += 1

        for k in range(paired, len(inserts)):
            rows.append(inserts[k])
            counts["insert"] += 1

    return {
        "rows": rows,
        "stats": counts,
    }
