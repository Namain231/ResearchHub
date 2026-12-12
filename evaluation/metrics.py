"""Retrieval quality metrics.

These functions score a result list. They do not contact a model and they do
not imply that a benchmark has been run.
"""

from __future__ import annotations


def recall_at_k(retrieved_ids: list[str], relevant_ids: set[str] | list[str], k: int) -> float:
    relevant = set(relevant_ids)
    if not relevant or k <= 0:
        return 0.0
    hit = sum(1 for item in retrieved_ids[:k] if item in relevant)
    return hit / len(relevant)


def precision_at_k(retrieved_ids: list[str], relevant_ids: set[str] | list[str], k: int) -> float:
    if k <= 0:
        return 0.0
    top = retrieved_ids[:k]
    if not top:
        return 0.0
    relevant = set(relevant_ids)
    hit = sum(1 for item in top if item in relevant)
    return hit / len(top)


def mean_reciprocal_rank(retrieved_ids: list[str], relevant_ids: set[str] | list[str]) -> float:
    relevant = set(relevant_ids)
    for index, item in enumerate(retrieved_ids, start=1):
        if item in relevant:
            return 1.0 / index
    return 0.0


def average(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)
