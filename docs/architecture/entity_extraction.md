# Entity extraction

The extraction boundary is the `EntityExtractor` protocol in `apps/api/app/services/graph_extraction.py`. The initial `RegexEntityExtractor` is a deterministic local baseline. It recognizes configurable regex spans by configured entity type and otherwise returns proper-name candidates as `OTHER`. It has no remote calls, model downloads, or paid API requirements.

Each candidate includes exact text and half-open normalized chunk offsets. The build pipeline validates the slice against the canonical chunk, maps the span to the original extracted document text, records extractor identity/version/configuration, and leaves confidence null because the baseline has no calibrated probability. Rule recognition is not a claim that a mention is factually correct.

Configure `GRAPH_ENTITY_TYPE_PATTERNS` as a JSON object from entity type to a Unicode regex. Supported types are configurable; common values include `PERSON`, `ORGANIZATION`, `LOCATION`, `CONCEPT`, `TECHNOLOGY`, `EVENT`, `DATE`, and `OTHER`. Unsupported or ambiguous cases remain candidates and should be reviewed before using a stronger extractor. spaCy or an LLM can be added behind the protocol later; neither is required for core operation.

Known limits: capitalization-based candidate discovery misses many languages and sentence-initial common nouns can be false positives. The default type is intentionally conservative. No extraction accuracy result is claimed. [Resolution](entity_resolution.md) is a separate step.
