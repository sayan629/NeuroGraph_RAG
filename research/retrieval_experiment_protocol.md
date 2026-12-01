# Retrieval experiment protocol

Freeze the corpus manifest, snapshot, encoder revision, normalization, chunking, tokenizer, target relevance unit, qrels, top_k and candidate-depth grid. Use one versioned snapshot per allowed candidate pool and compare the same evidence units. Run dense, sparse and hybrid against the same query set. Separate first-request projection build time from warm query time. Report warnings and failures per method. Do not mix degraded hybrid rows into valid hybrid measurements.

Use JSON Lines with a query ID, query string and a relevance map from stable IDs to nonnegative integer grades. The experiment config sets relevance_field to chunk_id or document_id and includes the dataset identifier, published snapshot and seed. The runner emits each returned identity, latency, relevant result count, Recall@K, Precision@K, MRR and nDCG plus the effective server configuration. When comparing document-level metrics, repeated document IDs occupy rank slots but gain no additional credit, per the fixed evaluator convention. Report this choice and use query-level pairing for uncertainty intervals.

```powershell
Set-Location D:\NeuroGraph-RAG\apps\api
.venv/Scripts/python -m app.services.benchmark ../../research/experiments/retrieval.toml ../../research/datasets/raw/qrels.jsonl ../../research/experiments/results/run.json
```

Start from [the example configuration](experiments/retrieval.example.toml). Development fixtures exercise the mechanics and supply no empirical benchmark conclusion. Use the shared [evaluation plan](evaluation_metrics.md) for reporting.
