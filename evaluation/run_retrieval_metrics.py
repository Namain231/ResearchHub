"""Score a retrieval result file. This does not run the models.

Expected JSON:
{
  "items": [
    {"retrieved_ids": ["a", "b"], "relevant_ids": ["b"]}
  ]
}
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.metrics import average, mean_reciprocal_rank, precision_at_k, recall_at_k


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python evaluation/run_retrieval_metrics.py results.json")
    payload = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    recalls = []
    precisions = []
    reciprocal = []
    for item in payload["items"]:
        retrieved = item["retrieved_ids"]
        relevant = item["relevant_ids"]
        k = int(item.get("k", 5))
        recalls.append(recall_at_k(retrieved, relevant, k))
        precisions.append(precision_at_k(retrieved, relevant, k))
        reciprocal.append(mean_reciprocal_rank(retrieved, relevant))
    print(
        json.dumps(
            {
                "count": len(recalls),
                "recall_at_k": average(recalls),
                "precision_at_k": average(precisions),
                "mrr": average(reciprocal),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
