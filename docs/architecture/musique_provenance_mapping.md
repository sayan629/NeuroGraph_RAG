# MuSiQue Paragraph Provenance Mapping

## Preparation identity

The local preparation utility assigns a stable preparation key to each distinct titled paragraph:

```text
musique-paragraph-v1:sha256(canonical_json([
  "musique-ans", dataset_version, "dev", title, paragraph_text_sha256
]))
```

Canonical JSON is UTF-8, sorted keys, compact separators, and unescaped Unicode. Text is preserved
without trimming or normalization. The content digest is SHA-256 of the exact UTF-8 encoding of
`paragraph_text`. Each occurrence stores the question ID, source-record digest, original paragraph
`idx`, and `is_supporting` label. Thus identical titled text can be deduplicated for a future corpus
while its distinct question references and source labels remain auditable. A text with a different
title receives a different preparation identity.

## Offset meaning

The preparation-level span is the entire exact paragraph string: start `0`, end Python `len(text)`.
The offset unit is Unicode code points in the decoded Python string. This is not a byte range, a
sentence annotation, or a canonical NeuroGraph source span. If a later ingestion step normalizes or
chunks the text, it must preserve an explicit mapping back to this exact source string and must not
reuse these offsets as normalized/chunk offsets without translation.

## Future system mapping

The import manifest reserves system identifiers as unassigned. A separately authorized ingestion
path must create and record the following mapping:

| Preparation record | Future project record | Required link |
|---|---|---|
| `source_paragraph_id` | source document/revision | retain dataset, release, split, source digest, title, exact text digest |
| exact paragraph text | published corpus snapshot | retain immutable snapshot ID and normalization/chunking profile |
| paragraph occurrence and source index | one or more chunks | retain chunk offsets back to the paragraph string |
| paragraph-level support label | canonical source span(s) | manually annotate and verify exact supporting sentence span(s) |
| reviewed entity/relation annotation | graph assertion identity | preserve assertion provenance and its canonical source-span reference |

No project UUID, snapshot ID, chunk ID, source-span UUID, entity, relation, or graph assertion is
fabricated during preparation. No database is read or modified. MuSiQue decomposition references
remain evaluation metadata and do not become Phase 7 query-to-hop plans automatically.

## Integrity checks

The `verify` command checks that the input file checksum matches saved sample metadata, smoke IDs are
a subset of full-sample IDs, paragraph content hashes and preparation identities match, whole-text
offsets equal the stored string length, and each paragraph occurrence points to a sampled question.
These checks establish file-level reproducibility only. They do not verify labels, annotations,
source-span semantics, graph assertions, or corpus publication.
