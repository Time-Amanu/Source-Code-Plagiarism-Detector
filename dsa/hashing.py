"""
K-Gram Rolling Hash & Structural Similarity Scoring.

Implements Rabin-Karp style polynomial rolling hashes over normalized token
k-grams, sorts the resulting hash arrays for O(log n) Binary Search lookups,
and computes both:
  1. Exact Token Fingerprint Similarity (Jaccard on k-gram hashes)
  2. Structural / Reordered-Block Similarity (order-independent line-block
     fingerprinting + token frequency cosine similarity)
so copied code is flagged even when variables are renamed or functions are reordered.
"""

from __future__ import annotations

import math
from typing import Dict, List, Set, Tuple

from dsa.sorting_search import binary_search, merge_sort_values


_BASE = 257
_MOD = 1_000_000_007


def _hash_token(token: str) -> int:
    """Deterministic polynomial hash of a single normalized token."""
    h = 0
    for ch in token:
        h = (h * 131 + ord(ch)) % _MOD
    return h


def compute_kgram_hashes(tokens: List[str], k: int = 5) -> List[int]:
    """
    Generate rolling hashes for all k-grams in a token stream.
    Falls back to smaller k if the file has fewer than k tokens.
    """
    if not tokens:
        return []
    effective_k = min(k, len(tokens))
    token_vals = [_hash_token(t) for t in tokens]

    hashes: List[int] = []
    # Compute initial window hash
    power = pow(_BASE, effective_k - 1, _MOD)
    current_hash = 0
    for i in range(effective_k):
        current_hash = (current_hash * _BASE + token_vals[i]) % _MOD
    hashes.append(current_hash)

    # Slide window using Rabin-Karp rolling hash update
    for i in range(effective_k, len(token_vals)):
        outgoing = (token_vals[i - effective_k] * power) % _MOD
        current_hash = (current_hash - outgoing + _MOD) % _MOD
        current_hash = (current_hash * _BASE + token_vals[i]) % _MOD
        hashes.append(current_hash)

    return hashes


def _cosine_token_similarity(tokens_a: List[str], tokens_b: List[str]) -> float:
    """Order-independent structural token distribution similarity (handles reordered functions)."""
    if not tokens_a or not tokens_b:
        return 0.0
    freq_a: Dict[str, int] = {}
    freq_b: Dict[str, int] = {}
    for t in tokens_a:
        freq_a[t] = freq_a.get(t, 0) + 1
    for t in tokens_b:
        freq_b[t] = freq_b.get(t, 0) + 1

    dot = 0
    for t, count in freq_a.items():
        if t in freq_b:
            dot += count * freq_b[t]

    mag_a = math.sqrt(sum(c * c for c in freq_a.values()))
    mag_b = math.sqrt(sum(c * c for c in freq_b.values()))
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.0
    return dot / (mag_a * mag_b)


def _line_block_similarity(lines_a: List[str], lines_b: List[str]) -> Tuple[float, int]:
    """
    Compare normalized non-empty lines regardless of function ordering.
    Returns (jaccard_score, overlapping_line_count).
    """
    set_a: Set[str] = {ln.strip() for ln in lines_a if len(ln.strip()) > 2}
    set_b: Set[str] = {ln.strip() for ln in lines_b if len(ln.strip()) > 2}
    if not set_a or not set_b:
        return 0.0, 0
    overlap = len(set_a & set_b)
    union = len(set_a | set_b)
    return (overlap / union if union else 0.0), overlap


def compare_token_streams(
    tokens_a: List[str],
    tokens_b: List[str],
    norm_lines_a: List[str],
    norm_lines_b: List[str],
    k: int = 5,
) -> Dict[str, float | int]:
    """
    Compute exact k-gram fingerprint similarity (using sorted hash arrays +
    binary search) and structural similarity (handling reordered functions).
    """
    hashes_a = compute_kgram_hashes(tokens_a, k=k)
    hashes_b = compute_kgram_hashes(tokens_b, k=k)

    # Sort unique hashes of B using custom Merge Sort so we can Binary Search them
    sorted_b = merge_sort_values(list(set(hashes_b)))
    unique_a = list(set(hashes_a))

    matched_hashes = 0
    for h in unique_a:
        if binary_search(sorted_b, h) != -1:
            matched_hashes += 1

    union_hashes = len(unique_a) + len(sorted_b) - matched_hashes
    kgram_jaccard = (matched_hashes / union_hashes) if union_hashes > 0 else 0.0

    # Structural metrics resilient to function reordering
    line_jaccard, overlapping_lines = _line_block_similarity(norm_lines_a, norm_lines_b)
    cosine_sim = _cosine_token_similarity(tokens_a, tokens_b)

    # Weighted composite score:
    # - 55% K-gram rolling hash match (catches contiguous/renamed logic)
    # - 30% Normalized line-set match (catches reordered functions/blocks)
    # - 15% Token frequency cosine (structural signature)
    combined = (0.55 * kgram_jaccard) + (0.30 * line_jaccard) + (0.15 * cosine_sim)

    return {
        "similarity_pct": round(combined * 100.0, 1),
        "kgram_pct": round(kgram_jaccard * 100.0, 1),
        "structural_pct": round(((0.65 * line_jaccard) + (0.35 * cosine_sim)) * 100.0, 1),
        "overlapping_lines": overlapping_lines,
        "matched_fingerprints": matched_hashes,
        "total_fingerprints": union_hashes,
    }
