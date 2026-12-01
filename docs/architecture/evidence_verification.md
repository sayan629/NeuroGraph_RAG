# Evidence verification

## Method boundary

The verification service uses a typed `EvidenceVerifier` protocol. The initial method is `deterministic-lexical` version `1`, configuration `lexical-v1`. It runs locally and has no paid API or ML dependency. Method name/version, model name/version when present, configuration version, and configuration digest are recorded on each result.

The baseline checks the original source span, canonical subject/object names and aliases, the predicate cue, direction, explicit local negation, and supported polarity. It recognizes a small deterministic set of common verb forms. It returns `SUPPORTED` only when an explicit cue occurs in a direct subject-to-object or recognized passive construction and the polarity/recorded date qualifier agrees. It returns `CONTRADICTED` only when a direct cue is present with opposing explicit polarity or a clearly different explicit year. It does not infer general entailment or factual truth.

## Classifications

| Classification | Meaning in this implementation |
|---|---|
| `SUPPORTED` | An explicit direct relation cue, endpoints, direction, and supported qualifiers match. |
| `CONTRADICTED` | An explicit direct relation has opposite polarity or a mismatching explicit year. |
| `INSUFFICIENT` | The source is available but does not contain enough relation evidence; entity co-occurrence alone is insufficient. |
| `UNCERTAIN` | Cue direction, temporal scope, or verifier execution cannot be resolved conservatively. |
| `SOURCE_UNAVAILABLE` | The source is missing, stale, unpublished, withdrawn for active assessment, or fails provenance validation. |

`support_kind` separately records direct, indirect, contradictory, co-occurrence, missing cue, ambiguous, or unavailable provenance. The baseline does not emit indirect support. Uncertainty remains separate from contradiction. Missing source text is never treated as an empty evidence passage or replaced with a similar passage.

The baseline emits no confidence score. Any future verifier score must record its calibration state and target; a normalized score alone is not a probability. Verification runs through a bounded four-worker executor and returns an uncertain, retryable result at the configured timeout. A synchronous plugin that ignores cancellation may continue in its worker until it returns; the worker cap prevents that from creating unbounded threads. Exceptions are reduced to a safe error type/message and do not leak credentials.

## Limits

This method has low recall for paraphrase, complex passive voice, coreference, scope, time, and negation. Predicate variants are lexical heuristics, not lemmatization. A relation extraction assertion remains an extraction result, not a fact verdict. NLI and LLM adapters remain optional extension points and are not enabled by the core suite.

The [verification API](verification_api.md) and [evaluation protocol](../../research/verification_experiment_protocol.md) define run inputs, audit fields, and manual quality assessment.
