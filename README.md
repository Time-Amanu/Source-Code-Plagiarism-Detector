# CodeGuard — Source Code Plagiarism Detector & Structural Diff Engine (Title 3)

A presentation-ready DSA project implementing multi-file code normalization, K-gram rolling hash similarity scoring, Pointer Sort, Binary Search, LCS side-by-side visual diffing, and a Two-Stack Undo/Redo revision history.

## Quick Start

```bash
python app.py
```

The server starts at `http://127.0.0.1:8000` and opens the dashboard in your default browser.

Run unit tests:
```bash
python -m unittest discover -s tests -v
```

## Architecture & Data Structures (Presentation Talking Points)

1. **Multi-File Codebase Normalization (`dsa/tokenizer.py`)**
   - Strips single-line (`#`, `//`) and block (`/* ... */`) comments while preserving string literals.
   - Canonicalizes user-defined identifiers (`VAR_1`, `VAR_2`, ...) so renamed variables still match.
2. **Exact & Structural Similarity Scoring (`dsa/hashing.py`)**
   - **Rabin-Karp K-Gram Rolling Hash** over normalized token windows + **Merge Sort** + **Binary Search** on sorted fingerprint arrays.
   - Combines k-gram fingerprint Jaccard, normalized line-block overlap, and token-frequency cosine similarity so reordered functions are still flagged.
3. **Line-by-Line Visual Diff (`dsa/diff_engine.py`)**
   - **Longest Common Subsequence (LCS) Dynamic Programming** producing side-by-side `equal`, `insert`, `delete`, and `replace` rows.
4. **Suspicious Submission Ranking & Filtering (`dsa/sorting_search.py`)**
   - **Pointer Sort (Index-Based Merge Sort)**: Sorts lightweight integer indices into comparison reports by similarity %, overlapping lines, or timestamp without copying file buffers.
   - **Binary Search**: $O(\log n)$ lookup on sorted Student IDs and sorted token hash arrays.
5. **Revision History & Undo Stack (`dsa/history_stack.py`)**
   - **Two-Stack Undo/Redo**: Tracks sequential edit snapshots so you can step backward/forward and watch similarity scores and diffs update live.
