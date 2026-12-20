# MuSiQue Local Preparation Protocol

**Status:** Preparation tooling implemented; no real dataset has been downloaded or prepared.
**Scope:** Local JSONL validation, deterministic answerable development sampling, and provenance
manifests. This protocol does not access a database, publish a corpus snapshot, run retrieval or
generation, or change Phase 8 answer acceptance.

## Expected local input

Use the official MuSiQue-Ans v1.0 development JSONL, obtained separately from the authors' release.
The preparation command never downloads it. Recommended raw location:
`D:\NeuroGraph-RAG\research\datasets\raw\musique_ans_v1.0_dev.jsonl` (ignored by Git).
Only a development split is accepted: the filename must contain a `dev` marker, or the operator
must use `--assert-dev-split` after checking the file's source. Filenames containing `train` or
`test` are rejected. An optional excluded-split ID list can be passed with `--forbidden-ids`.

Input is UTF-8 JSONL, one JSON object per nonblank line. Required fields are `id` (string or
integer), nonempty `question`, string `answer`, string-list `answer_aliases`, boolean `answerable`,
and `paragraphs` (list). Each paragraph must have a nonnegative unique `idx`, nonempty `title`,
nonempty `paragraph_text`, and boolean `is_supporting`. `question_decomposition` is recorded when
present; it is not transformed into runtime plans or graph relations. The implementation validates
these expected upstream fields, but no real release file has yet been checked in this workspace.

## Commands

Run from `D:\NeuroGraph-RAG` in PowerShell, using the repository's existing API virtual environment:

```powershell
$python = ".\apps\api\.venv\Scripts\python.exe"
$datasetInput = ".\research\datasets\raw\musique_ans_v1.0_dev.jsonl"
$outputDir = ".\data\benchmarks\musique\v1.0"

& $python .\apps\api\scripts\prepare_musique.py validate `
  --input $datasetInput --dataset-version v1.0 --output-dir $outputDir

& $python .\apps\api\scripts\prepare_musique.py prepare `
  --input $datasetInput --dataset-version v1.0 --output-dir $outputDir `
  --sample-size 500 --seed 42

& $python .\apps\api\scripts\prepare_musique.py verify `
  --input $datasetInput --output-dir $outputDir

& $python .\apps\api\scripts\prepare_musique.py export-import `
  --paragraph-manifest "$outputDir\paragraphs\paragraphs.jsonl" `
  --output "$outputDir\import_manifest_export.jsonl"
```

`validate` writes `reports/validation_report.json`. `prepare` writes a deterministic
`manifests/dev_500.jsonl` and its metadata, plus `manifests/dev_smoke_20.jsonl` selected as the
first 20 questions of the same SHA-256-ranked sample. The smoke sample is therefore a subset of the
500-question manifest. Re-running with the same input bytes, version, and seed gives the same
question IDs and paragraph identities; timestamps in metadata vary. Preparation refuses to
overwrite existing generated artifacts. Use a new output directory to prepare again.
If `prepare` used `--forbidden-ids`, pass the same file to `verify --forbidden-ids` so the verifier
can validate the exclusion checksum and reproduce the exact selected IDs.

The rank rule is `sha256("sha256-rank-v1" + NUL + decimal seed + NUL + original id)`, sorted by
digest and then ID. Only rows with `answerable: true`, valid required fields, unique IDs, and no
excluded-split ID match are eligible. Source labels and full source records are retained unchanged
inside each manifest row's `example` value. Invalid and unanswerable rows are reported and excluded;
they are not relabeled.

The import-manifest export command writes only a local JSONL mapping. It does not ingest documents.
The root `.gitignore` excludes `data/benchmarks/musique/` so raw or derived benchmark records are
not committed.

## Output and storage assumptions

- Raw input remains under `research/datasets/raw/`.
- Processed files are written below `data/benchmarks/musique/`.
- Each JSONL output includes original text/question material, so plan for output space roughly
  proportional to the source file size plus paragraph text duplication in the question manifest.
  Exact size depends on sampled questions and repeated paragraphs; measure actual output after
  preparation. This tool does not stage an archive or duplicate a dataset download.
- Corpus database/vector storage is not created by this tool. Snapshot space must be measured when
  a separately authorized ingestion design exists.

## Provenance semantics

Paragraph text is preserved as decoded from JSONL, without normalization. `start_offset=0` and
`end_offset=len(paragraph_text)` delimit the entire paragraph in Python Unicode code points. They
are exact offsets in this stored string, not original byte offsets and not a gold sentence span.
Deduplication keys include dataset name, release label, split, title, and exact paragraph-text
SHA-256. Every question occurrence retains its original paragraph `idx` and `is_supporting` flag.
The import manifest leaves NeuroGraph document, snapshot, chunk, and canonical span IDs empty for
the future ingestion service to allocate.

MuSiQue supporting-paragraph labels do not identify gold entities or relations and do not supply
sentence-level evidence spans. See [annotation readiness](musique_annotation_readiness.md) and the
[provenance mapping](../architecture/musique_provenance_mapping.md) before constructing evaluation
corpora.
