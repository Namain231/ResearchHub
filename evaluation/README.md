# Evaluation

This directory is a small scoring toolkit. It does not, by itself, prove that answers are faithful.

## Retrieval metrics

`evaluation/metrics.py` implements Recall@K, Precision@K, and mean reciprocal rank for a list of ids. `evaluation/run_retrieval_metrics.py` averages a JSON file:

```powershell
python evaluation/run_retrieval_metrics.py path\to\results.json
```

`dataset.example.json` is a template for questions and reference pages. Filling it in and running the script is a measurement. The numbers are only meaningful for the model, hardware, and index you record next to them.

No retrieval-quality or answer-faithfulness benchmark was executed as part of authoring this repository unless the completion notes for that session say otherwise and include the command output.

## What to record if you run one

- Embedding model and dimension
- LLM name and Ollama tag
- Chunk size, overlap, top-k, similarity threshold
- Machine CPU, RAM, and whether a GPU was used
- Number of documents and chunks
- The metric JSON from the script

## Timings the app already records

Ingestion stores `processing_stats` on the document (`extract_ms`, `chunk_ms`, `embed_ms`, `index_ms`, `total_ms`). Chat messages store `timings` for embed, retrieval, and generation. Those are measurements of a single run, not a benchmark suite.

Answer faithfulness and citation correctness are checked in code by attaching citations from retrieved rows and by skipping the LLM when retrieval is empty. That is a structural guarantee about the citation list, not a graded evaluation of the prose.
