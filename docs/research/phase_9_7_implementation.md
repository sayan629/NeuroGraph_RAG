# Phase 9.7 human annotation workflow

## Audit and implementation

The original smoke workspace contained 20 questions, 391 paragraph tasks, 400 occurrences, reviewer metadata and one existing span. Its last report showed a validation error. The reviewer registry had a Windows UTF-8 BOM. The validator now accepts that encoding for reviewer and annotation ledgers and accepts an explicit workspace path. The v1 record contracts are unchanged.

The CLI uses the original manifest for question, source text, and provenance lookups. Each reviewer works in a separate directory. Consolidation writes to a new directory and rejects duplicate annotation UUIDs and conflicting reviewer metadata. Writes use an exclusive workspace lock and replace one ledger atomically. The CLI checks a proposed record against the existing validator before saving. Run whole-workspace validation after consolidation and after review because decisions can affect other records.

## Windows PowerShell

From the repository root, set up separate workspaces. Choose the real pseudonyms and freeze the guideline version before collecting submissions.

```powershell
$py = '.\apps\api\.venv\Scripts\python.exe'
$cli = '.\apps\api\scripts\musique_review.py'
$validate = '.\apps\api\scripts\musique_annotations.py'
$base = '.\data\benchmarks\musique\v1.0\annotations'
$a = Join-Path $base 'reviewer-a'
$b = Join-Path $base 'reviewer-b'
$final = Join-Path $base 'smoke20-adjudication'
& $py $cli --workspace $a init reviewer-a guidelines-v1
& $py $cli --workspace $b init reviewer-b guidelines-v1
& $py $cli --workspace $a questions
$qid = '2hop__145220_58439'
& $py $cli --workspace $a question $qid
```

Use `paragraph <paragraph-id>` to view the original text and `find <paragraph-id> '<exact quote>'` to find every exact match. Choose the intended occurrence from the results. Alternatively, `quote <paragraph-id> <start> <end>` returns the exact slice for offsets you select. The resulting object is the `excerpt` or `mention`. Its offsets are Unicode code points and the original text remains intact.

For each decision, create a separate UTF-8 JSON payload outside the ledgers. Include `kind`, `question_id`, `paragraph_id`, and the fields below. The CLI adds author, time, provenance and draft status. It prints the record UUID. Supply your own stable `annotation_id` if you need repeated submissions of a payload to be rejected as duplicates. A submission without an ID receives a new UUID.

| Kind | Payload fields |
|---|---|
| `paragraph_review` | `outcome` and `notes`. Outcomes are `candidates_recorded`, `no_candidate`, and `uncertain`. |
| `span` | `claim_key`, `reasoning_step`, `classification`, and `excerpt`. Apply the five evidence classifications from the schema. |
| `entity` | `entity_key`, `entity_type`, `aliases`, and `mention` |
| `relation` | `subject_id`, `predicate`, `object_id`, `qualifiers`, `span_ids`, `uncertainty`, and `conflict_notes`. Use saved entity and span UUIDs from the same question and paragraph. |
| `plan` | `paths` and `uncertainty`. Each path is an ordered list of hops with `step`, `entities`, `required_relations`, `evidence_requirements`, `candidate_paragraph_ids`, and `span_ids`. |
| `disagreement` | `record_ids`, `resolution`, and `retained_ids`. Register the author as an adjudicator. |

```powershell
& $py $cli --workspace $a save reviewer-a .\draft.json
& $py $cli --workspace $a records --question $qid
& $py $cli --workspace $a progress
& $py $validate validate --workspace $a
```

Progress lists IDs with draft, approved or rejected records and unstarted tasks across all 20 questions and 391 paragraphs. A task can appear in multiple states if it has multiple records. Separate directories are workflow isolation. Use separate user accounts or controlled file sharing for access restrictions. Give blind graph reviewers only the blind context and guidelines, then have the coordinator bind their drafts to question occurrences with the reviewers' authorship preserved.

## Review and adjudication

Freeze each independent submission before sharing or merging. Review the existing span with its author before deciding whether to include the original workspace as an additional merge input. A merge reads existing records and copies them into a new ledger. It does not assign review decisions.

```powershell
& $py $cli --workspace $final merge $a $b
& $py $cli --workspace $final register reviewer-c guidelines-v1 --role adjudicator
& $py $cli --workspace $final records --question $qid
```

After both reviewers have compared evidence, use `review <reviewer> <annotation-id> <decision> '<rationale>' --status <status>`. Use `accept --status approved` only after human acceptance, `revise --status draft` to request a revision, or `reject --status rejected` to reject. With `accept --status draft`, an acceptance is recorded while the record stays open for another reviewer. Save revised content under a new UUID. Resolve the old draft explicitly. The reviewer who requested revision can subsequently reject that version and the previous rationale is retained in the notes.

Keep competing records in draft until adjudication. Approve spans and entities before dependent relations or plans. Enter disagreements as separate records, document the rationale, and make the members' final decisions match the retained IDs. Have a different registered reviewer accept the adjudication record. Maintain one approved plan per question, with accepted alternatives in its paths.

```powershell
& $py $validate validate --workspace $final --require-complete
```

## Validation and remaining work

Five automated tests passed. They cover Unicode and CRLF round trips, save and load, duplicate UUIDs, source hash and quote checks, reviewer isolation, merge, explicit approval, adjudication and BOM handling. Ruff and formatting passed. The CLI validated a temporary consolidation of the real workspace. It contained one existing record and failed the completion gate as expected. The original annotation files were preserved. Semantic correctness and inter-reviewer agreement require actual human decisions.

Next, appoint two independent reviewers and a separate adjudicator, freeze guidelines and agreement measures, review the existing span's provenance and ownership, then collect and adjudicate the remaining decisions. Canonical span promotion, Phase 7 conversion, and the existing E6/E7 blockers remain separate work.
