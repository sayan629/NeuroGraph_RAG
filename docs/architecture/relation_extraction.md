# Relation extraction

`RelationExtractor` is independent of entity extraction. The baseline `PatternRelationExtractor` applies only configured, case-insensitive patterns with named `subject` and `object` groups and an explicit predicate cue. Both captured spans must exactly match extracted entity mentions in the same sentence. The matched sentence text is retained as evidence. Co-occurrence alone creates no relation.

Configure `GRAPH_RELATION_RULES` with a JSON list. Each rule has `predicate`, `relation_type`, `pattern`, and optional string `qualifiers`. For example:

```json
[
  {
    "predicate": "founded",
    "relation_type": "FOUNDED",
    "pattern": "(?P<subject>Example Person) founded (?P<object>Example Company)",
    "qualifiers": {"polarity": "positive"}
  }
]
```

The pattern must match the normalized chunk text; evidence offsets use half-open code-point indices. The builder validates that the evidence slice and both entity mentions are genuine source substrings, then maps evidence to original text. Confidence remains null for the uncalibrated rule baseline. Qualifiers are included in stable assertion identity so explicit conflicting polarity, time, or scope assertions are retained separately. A relation assertion is an extracted proposition, not a fact verdict. Phase 2 source-span verification is deferred.
