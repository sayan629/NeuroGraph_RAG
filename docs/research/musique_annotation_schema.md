# MuSiQue human annotation schema v1

The Draft 2020-12 schemas `annotation.v1.schema.json` and `reviewers.v1.schema.json` define the local pilot format. The Python validator uses the same models that generate those schemas. Enter one JSON object per line in the file matching its `kind`.

Every record includes `schema_version` set to `musique-human-pilot-v1`, `dataset` set to `musique-ans`, `dataset_version` set to `v1.0`, an immutable UUID `annotation_id`, `question_id`, `paragraph_id`, the author’s pseudonymous `reviewer_id`, timezone-aware `created_at`, a `status`, and the two hashes from the paragraph task’s `provenance`. Create a UUID once per human record and retain it across repeated validation. For question-level plans or disagreements, use a paragraph involved in the record as the provenance anchor. The question ID resolves the exact original question in the question template.

| Kind | Human entry |
|---|---|
| `paragraph_review` | Record candidates, no candidate, or uncertainty, with notes |
| `span` | Claim key shared by reviewers, reasoning step, classification, exact excerpt |
| `plan` | One or more ordered paths, each with intermediate entities, required relations, evidence requirements, candidate paragraph IDs and reviewed span IDs per hop, plus uncertainty notes |
| `entity` | Entity key, type, aliases and exact mention |
| `relation` | Subject and object entity IDs, directed predicate, qualifiers, span IDs, uncertainty and conflict notes |
| `disagreement` | Competing record IDs, resolution rationale and retained IDs |

Excerpts and mentions have `start`, `end`, and `quote`. Use half-open Unicode code-point offsets over the exact original paragraph. Preserve line endings and Unicode composition. Classifications are `SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT`, `UNCERTAIN`, and `SOURCE_UNAVAILABLE`. Only the unavailable classification uses a null excerpt. Use normalized claim keys by reviewer agreement so conflicting judgments are comparable.

Register pseudonyms, roles, and guideline versions before authoring. Each review includes reviewer ID, decision, notes and a timezone-aware timestamp. Use `draft`, `approved`, or `rejected` for record status. Accepted plan hops and relation records require approved `SUPPORTED` span references. The local schema is a human ledger format. A future promotion step must translate plans into the Phase 7 contract and bind evidence to canonical snapshot, document and chunk pointers.
