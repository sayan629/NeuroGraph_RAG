# MuSiQue Preparation Implementation Validation

**Date:** 2026-12-01  
**Scope:** Local preparation utility, synthetic validation, and output contracts only.

## Implemented

- `apps/api/scripts/prepare_musique.py` exposes `validate`, `prepare`, `verify`, and `export-import`.
- `apps/api/app/services/musique_preparation.py` validates expected MuSiQue-Ans JSONL fields,
  filters answerable unique development examples, and reports invalid records, missing fields,
  excluded-split ID matches, support paragraph counts, and decomposition availability.
- Selection uses deterministic SHA-256 ranking and emits a full sample plus its first-20 smoke subset.
- Paragraph records preserve exact text, source checksum, support occurrences, and the full-paragraph
  Unicode code-point offsets. Import records leave application-generated IDs unassigned.
- `.gitignore` excludes `data/benchmarks/musique/`.
- Protocol, annotation readiness, and provenance mapping documents state the limitations and next
  annotation work.

## Validation boundary

Tests use synthetic records only. No official data file was present or downloaded, so expected
upstream fields have not been validated against an actual release in this workspace. No database,
corpus ingestion, graph construction, benchmark experiment, model provider, or Phase 8 acceptance
policy was exercised. This utility does not implement sentence-span, relation, entity, or query-plan
annotation.

The `prepare` operation refuses to overwrite generated artifacts. Preparation output contains source
questions and paragraph text and must remain ignored local data. A file-level `verify` result is not
evidence that the source labels or annotations are semantically correct.
