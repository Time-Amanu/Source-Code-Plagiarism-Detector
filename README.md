<div align="center">

# CodeGuard

**Source Code Plagiarism Detector & Structural Diff Engine**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Stdlib)-10B981?style=flat-square)
![Tests](https://img.shields.io/badge/Tests-7%2F7%20Passing-22C55E?style=flat-square)

A lightweight, dependency-free code similarity analyzer and side-by-side diff inspector built around explicit Data Structures & Algorithms implementations.

</div>

---

## Overview

**CodeGuard** scans multi-file source codebases (Python, C++, Java), normalizes syntax to strip away superficial edits, and flags structural plagiarism—even when comments are removed, variables are renamed, or functions are reordered.

It ships with a local web dashboard featuring **Split & Unified diff views**, **Raw vs. Normalized token inspection**, **instant author/file filtering**, and an **interactive Undo/Redo revision timeline**.

---

## Key Features

- **Code Normalization & Canonicalization** (`dsa/tokenizer.py`)
  - Strips `#`, `//`, and `/* ... */` comments while preserving string literals.
  - Normalizes whitespace and maps user-defined identifiers per function scope (`VAR_1`, `VAR_2`, ...) so renamed variables produce identical token streams.
- **K-Gram Rolling Hash & Structural Scoring** (`dsa/hashing.py`)
  - Uses Rabin-Karp polynomial rolling hashes over normalized token windows, sorted via Merge Sort and queried with Binary Search.
  - Combines K-gram fingerprint Jaccard similarity, order-invariant line-block matching, and token-frequency cosine similarity to catch reordered functions.
- **Line-by-Line Visual Diff** (`dsa/diff_engine.py`)
  - Bottom-up **Longest Common Subsequence (LCS)** dynamic programming engine producing `equal`, `insert`, `delete`, and `replace` alignments for both Split and Unified views.
- **Pointer Sort & Binary Search** (`dsa/sorting_search.py`)
  - **Pointer Sort (Index-Based Merge Sort)** ranks comparison reports by similarity percentage, shared lines, or timestamp without copying file buffers in memory.
  - **Binary Search** performs $O(\log n)$ lookups on sorted author lists and token fingerprint arrays.
- **Revision History & Undo/Redo Stack** (`dsa/history_stack.py`)
  - **Two-Stack** snapshot manager lets users edit code live, push snapshots, and step backward (`Undo`) or forward (`Redo`) while similarity scores and diffs recalculate in real time.

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/Time-Amanu/Source-Code-Plagiarism-Detector.git
cd Source-Code-Plagiarism-Detector

# 2. Launch the server and open the dashboard
python app.py
```

The app runs locally at **`http://127.0.0.1:8000`** with zero external packages required.

### Run Unit Tests

```bash
python -m unittest discover -s tests -v
```

---

## Data Structures & Complexity

| Component | Algorithm / Data Structure | Time Complexity | File |
|---|---|---|---|
| Normalization | Lexical Scanner + Scope Hash Map | $O(L)$ per file | [`dsa/tokenizer.py`](dsa/tokenizer.py) |
| Fingerprinting | Rabin-Karp K-Gram Rolling Hash | $O(T)$ per file | [`dsa/hashing.py`](dsa/hashing.py) |
| Report Ranking | Pointer Sort (Index Merge Sort) | $O(P \log P)$ | [`dsa/sorting_search.py`](dsa/sorting_search.py) |
| Exact Lookup | Binary Search (IDs & Hash Arrays) | $O(\log n)$ | [`dsa/sorting_search.py`](dsa/sorting_search.py) |
| Visual Diff | LCS Dynamic Programming | $O(M \cdot N)$ lines | [`dsa/diff_engine.py`](dsa/diff_engine.py) |
| Revision History | Two-Stack Undo / Redo | $O(1)$ per step | [`dsa/history_stack.py`](dsa/history_stack.py) |

---

## Project Structure

```text
├── app.py                        # Local HTTP server & JSON REST API
├── dsa/
│   ├── tokenizer.py              # Comment stripping & variable canonicalization
│   ├── hashing.py                # K-gram rolling hash & structural similarity
│   ├── sorting_search.py         # Pointer Sort & Binary Search
│   ├── diff_engine.py            # LCS line-by-line diff generator
│   ├── history_stack.py          # Two-stack Undo/Redo snapshot manager
│   └── engine.py                 # Pairwise analysis coordinator
├── sample_submissions/
│   └── submissions.json          # Pre-loaded demo dataset (Python & C++)
├── static/
│   ├── index.html                # Dashboard UI
│   ├── styles.css                # Light/Dark theme styles
│   └── app.js                    # Interactive diff, filters, and revision stepper
└── tests/
    └── test_dsa.py               # Unit tests for all DSA modules
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/reports` | Ranked pairwise reports (`sort_by`, `order`, `q`, `min_sim`) |
| `GET` | `/api/pair` | Side-by-side diff, metrics, and revision history for a pair |
| `POST` | `/api/submissions` | Add and analyze a new source submission |
| `POST` | `/api/revision/push` | Push an edited snapshot onto the pair's Undo stack |
| `POST` | `/api/revision/step` | Step `undo` or `redo` in revision history |
| `POST` | `/api/reset` | Reset workspace to the initial demo dataset |
