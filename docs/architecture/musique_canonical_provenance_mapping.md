# MuSiQue Canonical Provenance Mapping

## Purpose and key distinction

The prepared dataset creates stable **dataset paragraph IDs**; it does not create NeuroGraph document,
snapshot, chunk, source-span, assertion, or evidence IDs. Those project IDs must be assigned by the
canonical importer and then written to a verified mapping artifact. Do not substitute the prepared
paragraph ID for the Phase 4 canonical pointer.

## Mapping contract

For every prepared paragraph identity, the importer must emit an immutable mapping record such as:

```json
{
  "schema_version": "musique-canonical-map-v1",
  "dataset": "musique-ans",
  "dataset_version": "v1.0",
  "split": "dev",
  "source_dataset_sha256": "<raw JSONL checksum>",
  "source_paragraph_id": "<prepared paragraph identity>",
  "source_text_sha256": "<SHA-256 of exact paragraph_text UTF-8>",
  "title": "<exact original title>",
  "source_key": "dataset:musique-ans:v1.0:dev:<source_paragraph_id>",
  "source_locator": "dataset://musique-ans/v1.0/dev/paragraph/<source_paragraph_id>",
  "original_paragraph_offsets": {"start": 0, "end": "<Python len(text)>"},
  "offset_unit": "Unicode code points in exact paragraph_text",
  "snapshot_revision": "<canonical UUID>",
  "document_id": "<canonical UUID>",
  "document_revision_key": ["<snapshot UUID>", "<document UUID>"],
  "chunks": [
    {
      "chunk_id": "<canonical UUID>",
      "document_start": 0,
      "document_end": "<normalized chunk end>",
      "text_sha256": "<normalized chunk UTF-8 SHA-256>",
      "canonical_source_span_ids": ["<deterministic alias for an exact interval>"]
    }
  ],
  "question_occurrences": [
    {
      "question_id": "<original MuSiQue id>",
      "original_paragraph_index": 0,
      "source_record_sha256": "<canonical source record hash>",
      "is_supporting_in_dataset": false
    }
  ]
}
```

The support bit is occurrence-specific. Do not persist it as a global property of the document or
include it in indexed text or graph projection payloads. Keep the complete occurrence list in a
separate audit/evaluation sidecar. In the current sample, one paragraph identity may recur in several
question contexts; 9,997 occurrences map to 6,858 deduplicated paragraph IDs.

## Deterministic identity policy

The preparation ID is currently
`musique-paragraph-v1:` plus SHA-256 of canonical JSON for
`["musique-ans", dataset_version, "dev", title, paragraph_text_sha256]`.
The source record hash is over canonical JSON of the original decoded row. Both are dataset
provenance IDs, not application primary keys.

Use an isolated corpus ID for the dataset release/split and a unique source key such as
`dataset:musique-ans:v1.0:dev:<source_paragraph_id>`. The existing `stable_id` UUIDv5 convention can
then derive `document_id` from the corpus and source key, the snapshot from the complete frozen
manifest/configuration digest, chunk IDs from snapshot/document/normalized intervals, and source-span
aliases from the canonical snapshot/document/chunk/interval tuple. The manifest digest must cover
the dataset source checksum, release/split, paragraph IDs, exact content hashes, title, source-group
policy, normalization/chunking profile, and importer version. Reusing a snapshot key with a different
manifest is a conflict, never an update.

The PostgreSQL schema already has separate `documents.source_key`,
`document_revisions.title`, and `document_revisions.source_locator` fields. Current
`DocumentStore.publish()` fills all of source key and title from one filename and assigns one source
group per document. A dataset-specific publishing adapter must supply these fields separately and
preserve an explicit conservative origin-group assignment. Do not encode a lossy title into a
filename and then claim that it is the original title.

## Exact text and offset mapping

The preparation files preserve paragraph text as decoded from the raw JSONL without normalization.
Their paragraph-level interval is `[0, len(paragraph_text))` in Python Unicode code points. For the
actual 6,858 paragraphs, the current Phase 4 LF/NFC normalization changed **zero** strings. A safe
importer should nevertheless:

1. Encode each exact `paragraph_text` to UTF-8 without a BOM and verify its SHA-256 against
   `content_sha256` before extraction.
2. Require the extracted `original_text` to equal the exact paragraph string. Preserve its original
   UTF-8 bytes and original-text hash.
3. Store the normalizer version and normalized-text hash. If LF/NFC changes a future paragraph,
   retain original text and use Phase 4's grapheme-aware normalized-to-original map. Fail closed if
   the map or slice check disagrees; never normalize the saved original text or recompute the dataset
   paragraph offsets from normalized text.
4. Record `document_start`/`document_end` for every chunk. A relation sentence interval in paragraph
   coordinates is first translated to document coordinates, then to the containing chunk's local
   normalized interval, then through the normalization map to original offsets. Verify that the
   recovered original slice equals the reviewed sentence exactly.
5. Require each reviewed evidence span to fit wholly inside at least one canonical chunk. If it does
   not, revise the chunk profile before freezing the snapshot or mark that evidence mapping
   unresolved; do not truncate or split away words.

The actual default profile creates 7,736 chunks from the 6,858 paragraph documents; 762 paragraphs
are split. Therefore the canonical mapping is one paragraph to one document to one or more chunks,
not necessarily one chunk. A Phase 5 evidence row points to one chunk and one exact subspan. The
whole-paragraph interval can be represented by several chunk intervals if needed, with overlap
accounted for; do not pretend it is a single canonical span when it crosses chunk boundaries.

## Source groups and support provenance

Phase 4 source groups represent origin groups, and Phase 8 uses them for source-independence checks.
MuSiQue supplies titles but no source URL in these records. 426 of the 5,818 titles appear on more
than one distinct paragraph identity. Treat same-title paragraphs as a conservative shared group
when building the pilot; retain that this grouping is title-based and not verified URL-level origin.
Different titles alone do not prove independent origins. Until stronger provenance is reviewed, do
not make multi-source independence claims from the generated UUID count; keep plan minimum-source
requirements at one unless the source groups have been reviewed.

## Graph and citation links

After source mapping is verified, accepted manual graph annotations map their paragraph-relative
entity/relation/evidence intervals to canonical chunks and exact source tuples. Use the Phase 5
`graph_entity_mentions` and `graph_relation_evidence` tuples and deterministic `source_span_id`
aliases; store the annotation-record hash, reviewer/guideline version, and adjudication provenance
in extractor metadata. The Phase 6 resolver must re-resolve each evidence interval from PostgreSQL
before classifying it. Phase 7 then copies only those canonical IDs into validated plan/witness
references; Phase 8 re-resolves citations from the stored snapshot. At no step does a paragraph
support label alone create a verified relation or citation.

The source map and annotation ledger must retain question ID + original paragraph index alongside
the stable paragraph ID. Phase 5 relation-evidence rows do not have a question-ID column; the
question-to-paragraph-to-assertion relationship therefore remains in a versioned sidecar/import map,
and is not guessed from graph traversal.
