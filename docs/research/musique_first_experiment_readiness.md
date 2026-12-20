# MuSiQue First Experiment Readiness Inspection

**Inspection date:** 2026-12-01  
**Workspace:** `D:\NeuroGraph-RAG`  
**Scope:** Inspection only. This report is the only file created for this request. No source code,
experiment configuration, database record, or dataset was changed; no package was installed and no
benchmark was executed.

## Executive assessment

The current Phase 9 code can parse a local MuSiQue JSONL file in memory, validate basic fields,
produce deterministic sample IDs, build a provided-context manifest in memory, and record/export
observations that another process has already produced. It has **no dataset-preparation CLI, no
MuSiQue corpus materializer, no experiment registration CLI, and no E1–E7 execution runner**.

The application has a provider-independent Phase 8 generation API and an OpenAI-compatible HTTP
adapter. Groq can be configured through that adapter without a Groq package, but a real call has not
been made or tested. A single E7 run is structurally possible after building and annotating a
published corpus snapshot. A genuine E6/E7 final-answer comparison is blocked today: Phase 8 rejects
the Mode A source-verification ablation handoff, and Phase 9 does not connect replay responses to
Phase 8 or its artifact store.

### Findings at a glance

| Question | Finding |
|---|---|
| Dataset preparation command | None in this repository. `load_dataset()` is a Python function, not a CLI. |
| JSONL / dev-only / sample | MuSiQue JSONL is supported; a dev file can be passed with split=`dev`; deterministic IDs can be sampled. No command persists the processed split/sample, and sample IDs must be applied by caller code. |
| Corpus snapshots | Existing document-upload service can publish a snapshot from TXT/Markdown/PDF uploads. It is not wired to the MuSiQue adapter; all documents for a snapshot are published together. |
| Supporting paragraphs to exact graph spans | No adapter mapping exists. Gold paragraph flags/title are preserved, but not mapped to canonical document/chunk/span IDs, relations, or query plans. |
| Experiment command | `record` writes supplied JSONL observations; it does not run a system. No experiment-registration or execution CLI exists. |
| Groq | Generic `ANSWER_` settings can select `openai-compatible`; no `GROQ_API_KEY` alias exists in project settings. Provider calls remain untested. |
| Disk/GPU | D: had 202,332,925,952 bytes free (~188.4 GiB) at inspection. WMI listed AMD Radeon 860M with 512 MiB AdapterRAM; that does not establish usable accelerator memory. |

## Answers to the 20 inspection questions

### 1. What exact CLI command prepares a MuSiQue dataset?

**None exists in NeuroGraph-RAG.** The adapter is only
[`load_dataset()`](../../apps/api/app/services/phase9.py#L134), with integrity and sample helpers at
[`phase9.py`](../../apps/api/app/services/phase9.py#L216). It does not download, write a processed
split, emit a sample manifest file, or create corpus documents.

The MuSiQue authors' upstream `bash download_data.sh` downloads `musique_v1.0.zip`, installs
`gdown`, and unpacks the full archive ([official script](https://github.com/StonyBrookNLP/musique/blob/main/download_data.sh)).
That is **not** a project command and is not recommended under the stated limited-space constraint.
After a separate authorization to download, prefer the official author release, check its exact size
first, and selectively extract only the answerable dev JSONL with Python's standard `zipfile` module.
The currently accessible upstream instructions do not publish a reliable archive-size figure, so a
numeric archive reservation cannot be asserted here.

For reference only, after an authorized local download, the current adapter can be invoked from
`D:\NeuroGraph-RAG\apps\api` as follows. This reads the source split and prints a deterministic
sample-ID list; it does not persist a processed dataset or alter source labels:

```powershell
@'
import json
from pathlib import Path
from app.services.phase9 import load_dataset, sample_manifest, validate_dataset_integrity

path = Path(r"D:\NeuroGraph-RAG\research\datasets\raw\musique_ans_v1.0_dev.jsonl")
examples, manifest = load_dataset(path, "musique", "dev")
integrity = validate_dataset_integrity(examples)
ids_500 = sample_manifest(examples, 500, seed=42)
print(json.dumps({"input_manifest": manifest.__dict__, "integrity": integrity,
                  "smoke_ids": ids_500[:20], "validation_ids": ids_500}, indent=2))
'@ | .\.venv\Scripts\python.exe -
```

This is a programmatic adapter invocation, **not a supported preparation CLI**. Use the first 20 IDs
from the same frozen 500-ID manifest so the smoke sample is contained in the later validation
sample. Confirm the actual row count and integrity output against the selected upstream file before
accepting that manifest.

### 2. What exact input format and schema does the adapter expect?

MuSiQue is read as JSON Lines: one JSON object per nonblank line. The adapter requires a stable
`id` (string or integer) and nonempty string `question`. `answer` may be a string or absent/null;
`answer_aliases` defaults to an empty list of strings. From `paragraphs`, it reads dictionaries with
string `title`, string `paragraph_text`, and `is_supporting: true`. Each original row is also kept in
`BenchmarkExample.raw`.

The adapter does not require or normalize `answerable`, `question_decomposition`, `paragraphs[].idx`,
or other upstream fields; raw values remain in `raw`. The manifest's dataset version is explicitly
`unspecified` until a caller freezes the release. See [`load_dataset()`](../../apps/api/app/services/phase9.py#L134)
and the [Phase 9 dataset protocol](phase_9_dataset_protocol.md#adapter-and-integrity-contract).

### 3. Does the adapter support JSONL directly?

**Yes.** `_read_rows()` parses line-delimited JSON for `.jsonl`/`.ndjson` and always treats
`dataset="musique"` as JSONL, regardless of suffix. It reads the file as a whole into memory; it is
not streaming. See [`phase9.py`](../../apps/api/app/services/phase9.py#L99).

### 4. Can it process only the development split?

**Yes, if the caller supplies only the dev JSONL path and passes `split="dev"`.** The function checks
that the split label is one of `train`, `dev`, `validation`, or `test`; it does not inspect the
filename or prove the rows are from that split. The upstream answerable dev filename is
`musique_ans_v1.0_dev.jsonl`.

### 5. Can it select a deterministic small sample without modifying source labels?

**It can select deterministic IDs, but does not materialize/filter a sample itself.**
[`sample_manifest(examples, count, seed)`](../../apps/api/app/services/phase9.py#L228) samples using a
local seeded PRNG and returns sorted example IDs. It preserves raw examples and labels. A caller must
filter the `examples` list by those IDs and save the sample manifest. The inline example above
chooses 500 IDs using seed 42 and uses the first 20 for the smoke subset.

### 6. Where should the raw dataset be stored?

Recommended raw path:
`D:\NeuroGraph-RAG\research\datasets\raw\musique_v1.0.zip` and the selectively extracted
`musique_ans_v1.0_dev.jsonl`. The root `.gitignore` explicitly ignores `research/datasets/raw/`.
Keep the original archive and record its SHA-256 and official source/release so the input remains
reproducible. The Phase 9 adapter accepts a configurable path; it does not enforce this location.

### 7. Where are processed corpus files and experiment artifacts stored?

- **Processed intermediate text/manifests:** no Phase 9 output directory or writer is configured.
  A safe ignored location is `D:\NeuroGraph-RAG\.local\datasets\musique\processed\` (`.local/` is
  gitignored). `corpus_manifest()` currently returns an in-memory object with source text; it does
  not write files or create DB records.
- **Published runtime corpus:** PostgreSQL stores original and normalized document text, document
  revisions, chunks, and snapshots; Qdrant stores vector projections when configured. These are
  service/database records, not local processed corpus files.
- **Experiment artifacts:** the CLI requires an explicit output directory. The existing ignored
  project location is `D:\NeuroGraph-RAG\research\experiments\results\musique\`. Create the
  directory before invoking the CLI: `create_run_artifact()` does not create its root directory.
  CSV/Markdown export parent directories must also already exist.

### 8. How much temporary and permanent disk space should be reserved?

At inspection, D: had **202,332,925,952 bytes free (~188.4 GiB)**. `research/datasets/raw/` contained
no dataset files. The Hugging Face cache contains an `all-MiniLM-L6-v2` model directory; that is not
a MuSiQue dataset. WMI reported AMD Radeon 860M and 512 MiB AdapterRAM; it did not confirm usable
accelerator memory. Groq generation itself is remote; local embedding/index construction and Docker
database volumes still consume local storage.

The official archive byte size was not available from the checked upstream README/script, and no
corpus index exists to measure. Therefore use this preflight formula rather than a fabricated GB
estimate:

- **Temporary build headroom:** archive size (if downloading to staging) + extracted dev JSONL size
  + a second measured copy of the pilot's prepared corpus/index while it is being built.
- **Permanent:** preserved source archive + extracted JSONL/sample manifest + processed corpus
  manifest/text + PostgreSQL/Qdrant snapshot/index storage + raw per-example results and exports.
- Measure the pilot's DB/Qdrant volume growth and file sizes, then reserve at least twice that
  measured corpus/index growth for the 500-example preparation and index rebuild. This 2x is a
  planning margin, not a benchmark size measurement. Recheck D: and Docker's actual volume location
  immediately before the authorized download/build.

Avoid the upstream full-unzip script if space is tight: it expands train, dev, test, MuSiQue-Ans,
MuSiQue-Full, and leakage-audit data. The official script also invokes `pip install gdown`.

### 9. How are corpus snapshots created?

The existing route is `POST /api/v1/documents/upload?corpus=<name>` in
[`retrieval.py`](../../apps/api/app/api/retrieval.py#L33). It accepts supported document uploads,
then calls `DocumentStore.publish()` with the entire submitted file batch and current chunking
profile. A deterministic snapshot ID is based on corpus, normalization, chunking profile, and the
whole submitted file set. This is a publication operation, not an append-to-snapshot operation.
Upload defaults include a maximum of 8 files/request and 10 MB/request; the default maximum snapshot
size is 10,000 chunks. Therefore a large paragraph corpus cannot be uploaded as arbitrary batches
and treated as one snapshot without a dedicated preparation/publication path or explicit
configuration/design work.

After publication, `POST /api/v1/graph/build/{snapshot_id}` builds graph projections
([`graph.py`](../../apps/api/app/api/graph.py#L49)). The project has no MuSiQue conversion/import
command connecting JSONL paragraphs to document uploads, no dataset-specific corpus snapshot
builder, and no evidence that the configured graph relation rules cover MuSiQue facts. The example
`.env` has `GRAPH_RELATION_RULES=[]` by default.

### 10. How are MuSiQue supporting paragraphs mapped to source spans?

**They are not mapped by the Phase 9 adapter.** It preserves paragraph text, title, and
`is_supporting`; its integrity report explicitly returns
`source_span_annotations="unavailable_from_adapter"` ([`phase9.py`](../../apps/api/app/services/phase9.py#L234)).
Its provided-context manifest hashes title/text and retains source example IDs, but does not produce
project UUIDs for document/chunk/span or graph assertion IDs ([`phase9.py`](../../apps/api/app/services/phase9.py#L269)).

Before E6/E7, convert corpus paragraphs into canonical project documents, preserve the exact source
text, publish one frozen snapshot, and map each benchmark support paragraph/title to the resulting
document and chunk IDs. Then annotate the specific sentence/character spans that support each
required graph relation, link each relation assertion to those source spans, and prepare externally
validated query-to-hop plans with required entities, relations, and evidence requirements. MuSiQue's
paragraph-level `is_supporting` flag alone is not a relation-to-span annotation and cannot supply
these labels.

### 11. Does the existing implementation support exact original character offsets?

**The core ingestion/graph pipeline supports them; the MuSiQue adapter does not create them.**
`documents.py` preserves original text and maps NFC/line-ending normalization back to original
character positions. Graph mentions and relation evidence store `original_start_offset` and
`original_end_offset`; schema validators require exact text length to agree with the offsets. See
[`mapped_normalization()`](../../apps/api/app/services/documents.py#L149) and
[`GraphBuildService`](../../apps/api/app/services/graph.py#L39). The dataset adapter only retains
paragraph strings and supporting flags; it supplies no canonical span references or offsets.

### 12. What annotation work is still required before E6/E7?

For every selected example and frozen snapshot, prepare and version:

1. A validated complete query-to-hop plan: canonical entity keys/IDs, required directed relations,
   qualifiers, evidence thresholds, and required source groups.
2. Dataset-paragraph-to-project-document mapping, preserving titles, paragraph/sentence boundaries,
   exact text and snapshot revision.
3. Gold source-span intervals with exact source quote and original offsets for each graph assertion;
   relation-to-span links and adjudicated support/contradiction/uncertainty labels where those metrics
   are claimed.
4. A stable example ID → query ID → plan ID → snapshot mapping, plus answer aliases and supporting
   paragraph labels as evaluation-only data, never exposed to retrieval/generation.
5. A frozen verifier configuration and an annotation manifest recording annotators, adjudication,
   version, and file digests.

Do not use MuSiQue `question_decomposition` answers as runtime plans or evidence. Its original
research protocol says evaluation labels and gold reasoning are evaluation-only
([Phase 2 formulation](../../research/mathematical_formulation.md)).

### 13. What exact command registers an experiment?

**None exists.** `validate_experiment_configuration()` is a function; there is no experiment table,
register subcommand, or command that creates an experiment definition. The artifact config requires
`experiment_id`, `dataset`, `dataset_version`, `split`, `corpus_snapshot`, `seed`, and `metrics`
([`phase9.py`](../../apps/api/app/services/phase9.py#L322)). `record` accepts that JSON configuration
as an input, but writes a run artifact; it is not a separate registration operation.

### 14. What exact command executes or records an experiment?

**No Phase 9 command executes a baseline or calls the Phase 7/8 APIs.** The artifact command only
records already-produced per-example JSONL observations. From `D:\NeuroGraph-RAG\apps\api`, after
an authorized runner has created the frozen config and JSONL observations:

```powershell
.\.venv\Scripts\python.exe scripts\phase9_artifacts.py record `
  <config.json> <per-example-observations.jsonl> `
  D:\NeuroGraph-RAG\research\experiments\results\musique\ --status completed
```

Use `--status partial` or `--status failed` when appropriate. The writer creates a UUID-named JSON
artifact and refuses overwrite. It does not validate that all requested questions ran or aggregate
metrics. The existing `app.services.benchmark` is an older dense/sparse/hybrid retrieval API runner
that expects a custom TOML config and JSONL labels, but MuSiQue title labels are not mapped to
retrieval chunk IDs and it is not a Phase 7/8 benchmark runner
([`benchmark.py`](../../apps/api/app/services/benchmark.py#L16)).

### 15. What exact command exports its results?

From `D:\NeuroGraph-RAG\apps\api`:

```powershell
.\.venv\Scripts\python.exe scripts\phase9_artifacts.py export `
  <run-artifact.json> `
  --csv D:\NeuroGraph-RAG\research\experiments\results\musique\per-example.csv `
  --markdown D:\NeuroGraph-RAG\research\experiments\results\musique\summary.md
```

This exports raw per-example rows to CSV and writes a Markdown run stub. It explicitly does not
calculate aggregate scores. Destinations must not exist and their parent directory must exist.
There is no statistical-report or chart export command.

### 16. How does the experiment runner configure Groq?

There is no experiment runner/provider bridge. Phase 8 selects the existing
`OpenAICompatibleGenerationProvider`, which calls `POST {base_url}/chat/completions`, sends the
configured model, temperature, max token count, and JSON response format, and validates the returned
JSON locally ([`answer_generation.py`](../../apps/api/app/services/answer_generation.py#L135)). Groq
documents OpenAI-compatible base URL `https://api.groq.com/openai/v1`
([Groq compatibility docs](https://console.groq.com/docs/openai)). The project code currently uses
JSON Object Mode (`response_format: {type: json_object}`), not Groq's JSON-Schema Structured Outputs.
Groq documents JSON Object Mode as syntax-only; local schema validation and bounded retries remain
important ([Groq structured outputs](https://console.groq.com/docs/structured-outputs)).

### 17. What environment variable names are expected?

`AnswerSettings` uses the `ANSWER_` prefix and loads the repository-root `.env`
([`answer_config.py`](../../apps/api/app/core/answer_config.py#L11)). Set these in the process
environment or an untracked local `.env` (never commit a key):

```dotenv
ANSWER_PROVIDER=openai-compatible
ANSWER_BASE_URL=https://api.groq.com/openai/v1
ANSWER_API_KEY=<Groq API key>
ANSWER_MODEL=openai/gpt-oss-20b
ANSWER_TEMPERATURE=0.0
ANSWER_MAX_OUTPUT_TOKENS=2048
ANSWER_TIMEOUT_SECONDS=30
ANSWER_RETRY_LIMIT=1
ANSWER_PROMPT_VERSION=grounded-claims-v1
ANSWER_CONFIGURATION_VERSION=musique-groq-gpt-oss-20b-v1
ANSWER_VERIFICATION_CONFIGURATION_VERSION=claim-lexical-v1
```

The application expects `ANSWER_API_KEY`, **not** `GROQ_API_KEY`; Groq's own SDK examples commonly
use `GROQ_API_KEY`, but this project uses its generic `ANSWER_` settings. The root `.env.example`
currently has an `OPENAI_API_KEY` placeholder and no `ANSWER_` entries. Do not put a real key into
that tracked example file.

### 18. How is the provider/model recorded?

Phase 8 `GenerationMetadata` stores provider name (`openai-compatible`), model ID, temperature,
maximum output tokens, timeout, retry count, prompt/config versions, a configuration digest,
completion-token usage when returned, duration, and timestamp. It currently sets `model_version`
and measured cost to null; it captures completion tokens but not prompt tokens. The experiment
artifact CLI does not query the answer config or API and stores only the caller-supplied config/rows.
The runner must preserve the full `/api/v1/answers/config` response and each generation metadata
object in every raw per-example row. Pin the model ID and date because provider availability and
aliases can change.

### 19. Can the current implementation execute a real Phase 7-to-Phase 8 pipeline?

**A single E7 request is architecturally supported, but the repository is not data-ready or
experiment-ready.** If PostgreSQL, a published document/index snapshot, graph assertions with source
evidence, Phase 6 verification, a validated supplied plan, and the provider are available, run
`POST /api/v1/agra/run` and then `POST /api/v1/answers/generate` with the returned AGRA run ID. Phase
7 returns an answer-ready handoff; Phase 8 performs generation and claim/citation release checks.
Current Phase 8 validation says no end-to-end published-snapshot/graph/verification/run fixture and
no real provider call have been exercised ([validation report](../architecture/phase_8_validation.md#integration-boundaries-and-pending-checks)).

### 20. What prevents a genuine paired E6/E7 run today?

- No MuSiQue file/sample/corpus-import command or benchmark corpus snapshot exists.
- Supporting paragraphs are not mapped to canonical source spans, graph assertions, or validated
  query-to-hop plans. The example graph relation rules are empty by default.
- Phase 7 replay requires a stored source run and still-available published snapshot. It replays
  recorded candidate references against the current verifier and reports `replay_exact=false`;
  service latency is new and source policy/configuration can differ.
- The Phase 7 paired API returns `candidate_stream_matched` and documents same source query/snapshot/
  plan/budgets; Phase 9's `paired_replay_eligibility()` additionally requires explicit
  `snapshot_match`, `budget_match`, and `query_plan_match` booleans, but no adapter currently derives
  those fields. A report adapter must preserve attempted pairs and exclude missing/mismatched cases.
- Most decisively, Phase 8 rejects Mode A handoffs by default (`ANSWER_ALLOW_ABLATION_HANDOFF=false`)
  and then independently rejects any handoff whose `source_verification_status` is not `enabled`.
  Enabling the flag alone does not make E6 usable for Phase 8 answer generation
  ([`answer_pipeline.py`](../../apps/api/app/services/answer_pipeline.py#L190)). Do not change this
  behavior without an approved, explicitly designed ablation evaluation contract.
- There is no Phase 9 orchestrator to run both answer calls with matched settings, collect raw
  outcomes, or associate them with replay eligibility. Groq's real call, usage, schema behavior,
  and cost are untested.

## Minimal pilot recommendation

1. **Dataset:** use MuSiQue-Ans v1.0 development only, filename
   `musique_ans_v1.0_dev.jsonl`. Phase 1's frozen dataset note lists 2,417 dev rows, but the actual
   downloaded release must be checked by hash/count. Keep MuSiQue-Full and train/test outside this
   first pilot. The author repository states CC BY 4.0 and notes leakage risks if using its seed
   datasets ([official README](https://github.com/StonyBrookNLP/musique/blob/main/README.md)).
2. **Smoke sample:** deterministically choose 500 dev IDs with seed 42, persist that full manifest,
   and use its first 20 sorted IDs as the smoke subset. This makes the smoke examples a subset of the
   later validation selection without modifying source rows. Treat 20 only as a pipeline smoke test,
   not a statistically conclusive benchmark or a basis for a hypothesis decision.
3. **Subsequent validation:** use the frozen 500-ID manifest as a larger development validation
   sample. Report it as a development-set experiment, not held-out test performance. Verify sample
   composition by hop/question metadata without feeding gold decomposition answers to retrieval or
   generation. Before confirmatory claims, preregister endpoints, paired analysis, margins and power
   using development-only results and preserve an untouched evaluation set.
4. **Corpus setting:** label this first task `MuSiQue-Ans dev provided-context`; do not call it
   open-corpus retrieval. Build a stable context corpus from the authorized dev paragraphs without
   `is_supporting`, answers, answer aliases, decomposition answers, or support labels in indexed
   content. The current project cannot ingest this corpus as one snapshot through the existing
   Phase 9 code; a controlled corpus-import path and relation/plan annotations are prerequisites.
5. **Groq:** recommend pinning `openai/gpt-oss-20b` for the first integration smoke because Groq's
   current model documentation lists it as a production model and lists it as supporting strict
   structured outputs. Record the model ID and inspection date. The application presently uses JSON
   Object Mode rather than strict JSON Schema; check compatibility and local validation before a
   paid run. Provider model availability can change ([Groq model list](https://console.groq.com/docs/models),
   [structured-output support](https://console.groq.com/docs/structured-outputs)).
6. **Generation controls:** freeze temperature 0.0, `max_output_tokens=2048`, timeout 30 seconds,
   retry limit 1, prompt version `grounded-claims-v1`, and the explicit generation and verifier
   configuration versions shown above. Groq documents that temperature 0 is converted to `1e-8`;
   keep settings identical in both arms and record effective request metadata. This is a proposed
   reproducibility configuration, not a tested provider result.
7. **Pairing:** create a stored source run, then call paired replay. Require
   `candidate_stream_matched=true` and independently verify same source/snapshot, budget, query plan,
   candidate evidence references, and graph assertion IDs. Preserve every attempted pair, including
   exclusions and their exact reasons. Do not release Mode A through Phase 8 until a valid approved
   method exists to evaluate E6 answers under the Phase 8 release gate.
8. **Raw records:** retain one JSONL row per attempted question/arm with source example ID, query and
   plan IDs, dataset/file digest, corpus snapshot, both AGRA run IDs, candidate/graph IDs, replay
   eligibility/exclusion reason, action and stopping traces, answer outcome, claims/citations,
   generation/provider metadata, token/latency measures, and configuration versions. Artifact
   storage accepts caller-supplied rows but does not produce these rows itself.

## Exact next execution sequence after separate authorization

1. Recheck D: free space and Docker data-volume location; check the official archive size and confirm
   whether one full zip plus selected extraction/headroom fits. Do not invoke the upstream script
   blindly; it installs `gdown` and unpacks the full archive.
2. Download only from the official MuSiQue author release after approval. Keep the source zip under
   `research/datasets/raw/`; selectively extract the answerable dev JSONL. Record URL, version, terms,
   size, SHA-256, row count, and exact extraction member.
3. Invoke the current adapter on that dev JSONL; validate missing answers/support-title errors and
   save the raw-input manifest. Freeze the deterministic 500-ID sample manifest and define the smoke
   subset as its first 20 IDs.
4. **Before DB ingestion**, resolve the missing corpus/annotation capability: materialize stable
   documents from the dev paragraph pool, preserve exact original text and boundaries, map support
   paragraphs to canonical document/chunk IDs, annotate relation-specific source spans, create
   validated query-to-hop plans, freeze graph relation extraction, and verify snapshot/chunk limits.
5. Publish one snapshot containing the complete intended corpus, record document/chunk/index
   configuration, then build and inspect the graph and source-span evidence. The current upload API
   batch/file limits and Phase 9 missing importer must be addressed in a separately approved
   implementation step before this stage is runnable.
6. Configure the Phase 8 environment variables above without committing credentials. Verify
   `/api/v1/answers/config` reports `provider_available=true`, and run only an explicitly authorized
   single-request provider smoke on an approved fixture before any benchmark batch.
7. Run and preserve one E7 development smoke path first. For E6/E7, first resolve the Phase 8 Mode A
   rejection and implement an approved evaluation method; then execute stored-source paired replay,
   apply strict match/exclusion checks, and keep settings and candidate stream identical.
8. Save raw per-example JSONL and frozen JSON config; use the `record` command above only after rows
   actually exist. Export with the exact `export` command and perform analysis separately; the
   current Markdown export is a metadata stub, not an aggregate results report.

## Repository references

- Phase 9 adapter, integrity, sample, corpus, stats, eligibility, and storage functions:
  [`phase9.py`](../../apps/api/app/services/phase9.py#L99).
- Phase 9 artifact CLI (only `record` and `export`):
  [`phase9_artifacts.py`](../../apps/api/scripts/phase9_artifacts.py#L32).
- Baseline and ablation inventories, not executable baseline adapters:
  [`phase9.py`](../../apps/api/app/services/phase9.py#L54) and
  [`phase9.py`](../../apps/api/app/services/phase9.py#L88).
- Existing Phase 4 retrieval benchmark runner:
  [`benchmark.py`](../../apps/api/app/services/benchmark.py#L16).
- Phase 7 run/replay and candidate stream gate:
  [`agra.py`](../../apps/api/app/api/agra.py#L46).
- Phase 8 provider settings, endpoint, and handoff checks:
  [`answer_config.py`](../../apps/api/app/core/answer_config.py#L11),
  [`answer_generation.py`](../../apps/api/app/services/answer_generation.py#L135),
  [`answer_pipeline.py`](../../apps/api/app/services/answer_pipeline.py#L190),
  [`answers.py`](../../apps/api/app/api/answers.py#L46).
- Document upload and graph build endpoints:
  [`retrieval.py`](../../apps/api/app/api/retrieval.py#L33),
  [`graph.py`](../../apps/api/app/api/graph.py#L49).
- Existing Phase 9 outcome register remains empty:
  [`phase_9_results.md`](phase_9_results.md#L3).
