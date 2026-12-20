# Phase 9 Validation Report

**Date:** 2026-12-01  
**Scope:** Adapter, metric, paired eligibility, statistics, and artifact code validation.  
**Status:** Local implementation validation; no empirical experiment validation.

## Components and test evidence

The test suite covers synthetic MuSiQue/2Wiki/HotpotQA-shaped inputs, stable IDs, raw labels/context,
manifest hashing, duplicate IDs, split disjointness, provided-context corpus IDs, no open-corpus
guessing, answer metrics, paired statistics, replay eligibility, configuration validation, and
create-only JSON/CSV/Markdown storage.

Dataset adapter tests: 8 passed (`apps/api/.venv/Scripts/pytest.exe tests/test_phase9.py -q`).
These tests use synthetic fixtures and are not dataset results.

## Final local validation

- `apps/api/.venv/Scripts/pytest.exe tests`: **86 passed**.
- `apps/api/.venv/Scripts/ruff.exe check .`: **All checks passed**.
- `apps/api/.venv/Scripts/mypy.exe app scripts/phase9_artifacts.py`: **No issues in 62 source files**.
- `git diff --check`: passed. No migration or frontend changes were made.

## Dataset and integration status

No real benchmark dataset, canonical span annotation, benchmark corpus/index/graph snapshot, or
answer-generation provider was present or downloaded. No experiment or statistical conclusion was
produced. The E1–E7 registry records intent/fidelity only. Phase 7 paired replay has no full live
service integration test in this phase. Threshold calibration and model cost are unavailable.

## Known limits and safety

The runner writes supplied records but does not orchestrate service calls; exact E1–E7 execution is
pending. Corpus manifest generation covers only provided context. The Wilcoxon large-sample fallback
uses a normal approximation without tie-adjusted variance; disclose this if used. Dataset license
and official test access must be rechecked for each frozen release. Earlier research and phase
semantics were not changed. Phase 10 was not started.
