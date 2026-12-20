# Phase 9 Experiment Runner and Artifact Contract

## Implemented contracts

`app.services.phase9` provides local-only official-format dataset adapters, SHA-256 manifests,
duplicate/split checks, deterministic sample IDs, provided-context corpus manifests, common answer,
citation, abstention and paired replay metrics, E1–E7/A1–A7 registries, paired statistical routines,
and JSON/CSV/Markdown artifacts. Callers must provide real observations; the module does not invoke
Phase 4–8 services or a model and does not fabricate missing measurements.

`apps/api/scripts/phase9_artifacts.py record CONFIG OBSERVATIONS OUTPUT_DIR` validates a frozen JSON
configuration and stores supplied JSONL rows as a new immutable run. Its `export RUN --csv PATH
--markdown PATH` command creates exclusive CSV and Markdown exports. This is the reproducibility and
artifact entry point; it does not execute a baseline or derive predictions.

Each JSON artifact contains a schema version, immutable UUID, UTC timestamp, status, Git SHA and
dirty state when available, configuration, and raw per-example results. Exclusive file creation
prevents overwrite. Export destinations also use exclusive creation. Keep output artifacts outside
source code and datasets in configured external locations; never commit large/private source data.

Required run configuration includes experiment ID, dataset/release, split, corpus snapshot, seed,
and metric versions. Extend with manifest digest, model/provider and prompt versions, embedding,
chunking, BM25, graph, verification, AGRA, answer-generation, software/hardware, runtime and resource
usage. Record unknown values as null and explain why. Failed and partial attempts should be retained
with their status and failure details, not replaced by a rerun.

## Deliberate boundary

This component is an artifact/evaluation harness, not a live benchmark orchestrator. No Phase 4–8
service adapter is wired into it, and Phase 7 live paired replay is not validated end to end. Resume
must use a new immutable attempt ID and explicitly reference the prior attempt; completed artifacts
cannot be overwritten. Matrices and repeats must be expanded into explicit immutable configurations.
No database migration is needed because the existing PostgreSQL schema has no experiment-specific
records and experiment files are reproducibility artifacts rather than runtime product state.

The current results register is empty. No chart is emitted without actual saved observations.
