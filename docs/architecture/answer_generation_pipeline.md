# Answer generation pipeline

The processing order is fixed: load canonical AGRA run → validate the stored handoff →
resolve its evidence from immutable source records → retain verification classes and
source groups → derive one claim per required plan relation → generate structured claim
sentences → verify claim wording and exact source spans → apply grounding and citation
gates → persist the full audit response.

No endpoint accepts evidence text, query plans, citations, or handoffs from the caller.
The only generation input is an AGRA run ID. Phase 8 never launches retrieval. If a
required source or relation is missing, it records `INVALID_HANDOFF` or `ABSTAINED` and
requires another AGRA run.

Generation has bounded output size, timeout, and retry configuration. Only provider
transport/provider errors are retried. Malformed JSON, wrong claim keys, or out-of-plan
evidence references fail closed. Provider `unavailable` is the default unless an explicit
OpenAI-compatible endpoint and model are configured.

The source verifier uses exact endpoint/predicate and qualifier checks. This deterministic
baseline can miss paraphrases and does not establish semantic entailment. The prompt's
uncertainty instruction is not a verification substitute. No calibration data is available.
