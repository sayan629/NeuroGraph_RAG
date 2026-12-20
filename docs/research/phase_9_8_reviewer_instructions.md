# Phase 9.8 reviewer instructions

Both existing workspaces are ready for independent drafting. Each has its registered account (`reviewer-a` or `reviewer-b`), zero annotation records, 20 unstarted questions, and 391 unstarted paragraphs. Both passed draft validation with 411 pending tasks each. The cohort has 400 question–paragraph occurrences. Use question and paragraph IDs together when a paragraph recurs.

## 1. Open your assignment

Run from PowerShell. Each reviewer selects their own registered account and workspace. Agree on the guideline version, predicate vocabulary, claim keys, and agreement measures before starting.

```powershell
Set-Location 'D:\NeuroGraph-RAG'
$py = '.\apps\api\.venv\Scripts\python.exe'
$cli = '.\apps\api\scripts\musique_review.py'
$validator = '.\apps\api\scripts\musique_annotations.py'
$base = '.\data\benchmarks\musique\v1.0\annotations'
$reviewer = 'reviewer-a' # Reviewer B uses reviewer-b
$work = Join-Path $base $reviewer
& $py $cli --workspace $work questions
$qid = '2hop__145220_58439'
$q = & $py $cli --workspace $work question $qid | ConvertFrom-Json
$q.question
$q.candidates | Format-Table index, title, paragraph_id
$paragraphId = $q.candidates[0].paragraph_id # Change the index to inspect another candidate
$paragraph = & $py $cli --workspace $work paragraph $paragraphId | ConvertFrom-Json
$paragraph.original_text
```

Judge each candidate against a specific hop. Check entity identity, relation direction, and whether the text establishes the fact or merely mentions the topic. Record useful, absent, or uncertain candidates with a short reason. Keep answers, decomposition labels and support flags outside review. If blind graph annotation is conducted separately, provide only paragraph text, IDs and guidelines before the coordinator links submissions to the question task map.

## 2. Select exact text and save a draft

Copy a continuous quote from the decoded `original_text`. Include enough context to identify the entity and relation. Look at every match if the phrase repeats. Offsets are zero-based Unicode code points, with an exclusive end. Preserve spaces, line endings and Unicode composition.

```powershell
$selectedText = Read-Host 'Paste an exact single-line source excerpt'
& $py $cli --workspace $work find $paragraphId $selectedText
$start = [int](Read-Host 'Enter the chosen start offset')
$end = [int](Read-Host 'Enter the chosen end offset')
& $py $cli --workspace $work quote $paragraphId $start $end
```

For a multiline quote, use `quote` with selected offsets and copy its returned object. A malformed quote or a source hash mismatch fails validation.

Create one UTF-8 JSON object in a separate payload file. The required common input fields are `kind`, `question_id`, and `paragraph_id` from the same occurrence. For a plan or disagreement, anchor the record to a relevant candidate paragraph. The CLI supplies `schema_version`, `dataset`, `dataset_version`, `reviewer_id`, `created_at`, provenance hashes, draft status, and empty reviews. You may include a stable UUID as `annotation_id` to prevent duplicate resubmission of the same payload.

| Kind | Required additional fields |
|---|---|
| `paragraph_review` | `outcome` (one of `candidates_recorded`, `no_candidate`, `uncertain`), `notes` |
| `span` | `claim_key`, `reasoning_step`, `classification`, `excerpt` |
| `entity` | `entity_key`, `entity_type`, `aliases` (array), `mention` |
| `relation` | `subject_id`, `predicate`, `object_id`, `qualifiers` (string map), `span_ids` (nonempty UUID array), `uncertainty`, `conflict_notes` |
| `plan` | `paths` (array of nonempty ordered hop arrays), `uncertainty` |
| `disagreement` | `record_ids` (at least two UUIDs), `resolution`, `retained_ids` (UUID array drawn from targets) |

A hop has `step`, `entities`, `required_relations`, `evidence_requirements`, `candidate_paragraph_ids`, and `span_ids`. Use annotation UUIDs for entity and span references. A relation refers to entities and spans from its question and paragraph. Each hop draws spans from its own candidate paragraphs. Excerpts and mentions have `start`, `end`, and `quote`. Classifications are `SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT`, `UNCERTAIN`, and `SOURCE_UNAVAILABLE`. Only `SOURCE_UNAVAILABLE` uses a null excerpt. Record ambiguity and alternative valid paths explicitly.

**Illustrative payload shape only. Replace every placeholder with your own input before saving.**

```json
{
  "kind": "paragraph_review",
  "question_id": "<question ID>",
  "paragraph_id": "<full paragraph ID>",
  "outcome": "<choose an allowed outcome after reading>",
  "notes": "<write your own rationale>"
}
```

```powershell
$payloadPath = Read-Host 'Path to your completed JSON payload'
& $py $cli --workspace $work save $reviewer $payloadPath
& $py $cli --workspace $work records --question $qid
& $py $cli --workspace $work progress
& $py $validator validate --workspace $work
```

Progress lists unstarted, draft, approved and rejected task IDs. A task can appear in more than one state. Validation writes `validation_report.json` to the selected workspace. Draft validation can succeed while coverage remains incomplete.

## 3. Work independently and freeze submissions

Reviewer A and Reviewer B receive identical inputs and guidelines. Each reviews the entire assignment and retains their own judgments, including disagreements with the source. Close your editing session before copying. Use separate accounts or controlled directories if access isolation is needed. The CLI uses local pseudonyms and has no authentication. Share frozen submissions only after both are finished.

The CLI has no export or freeze command. Use a new directory and hash its files. Preserve the snapshot and CSV together. Treat the snapshot as read-only after hashing.

```powershell
$freezeRoot = Join-Path $base ('phase98-freeze-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $freezeRoot | Out-Null
foreach ($name in 'reviewer-a','reviewer-b') {
    $frozen = Join-Path $freezeRoot $name
    Copy-Item -LiteralPath (Join-Path $base $name) -Destination $frozen -Recurse
    Get-ChildItem -LiteralPath $frozen -File |
        Get-FileHash -Algorithm SHA256 |
        Export-Csv -LiteralPath "$frozen.sha256.csv" -NoTypeInformation -NoClobber
}
```

## 4. Merge and adjudicate after both submissions are frozen

Use a new merge destination. Keep duplicate records with distinct UUIDs available for comparison. A duplicate UUID across submissions aborts the merge. Review any validation errors, including contradictory claims, before finalizing.

```powershell
$merged = Join-Path $freezeRoot 'adjudication'
& $py $cli --workspace $merged merge (Join-Path $freezeRoot 'reviewer-a') (Join-Path $freezeRoot 'reviewer-b')
if ($LASTEXITCODE -ne 0) { throw 'Merge failed' }
$adjudicator = Read-Host 'Enter the agreed adjudicator pseudonym'
$guidelines = Read-Host 'Enter the agreed guideline version'
& $py $cli --workspace $merged register $adjudicator $guidelines --role adjudicator
& $py $cli --workspace $merged records --question $qid
```

Compare both records against the source. Keep competing records in draft while you resolve differences in entity identity, meaning, support or offsets. The independent adjudicator authors a disagreement payload and saves it to the merged workspace. Review the retained and excluded records so their statuses agree with `retained_ids`. Another registered reviewer reviews the adjudication record. Preserve genuine conflicting evidence and document its effect on the plan. Approve prerequisite spans and entities before relations and plans. Keep one approved plan per question with accepted alternatives in `paths`.

Use the following review command after making a human decision. Allowed pairs are `accept / approved`, `accept / draft`, `revise / draft`, and `reject / rejected`. The actor must differ from the author. Save revised content with a new UUID and explicitly close the superseded draft.

```powershell
$actor = Read-Host 'Registered reviewer pseudonym'
$recordId = Read-Host 'Draft annotation UUID'
$decision = Read-Host 'Decision: accept, revise, or reject'
$status = Read-Host 'Resulting status: draft, approved, or rejected'
$rationale = Read-Host 'Your review rationale'
& $py $cli --workspace $merged review $actor $recordId $decision $rationale --status $status
& $py $validator validate --workspace $merged --require-complete
```

## Completion checklist

- [ ] Both independent ledgers are frozen with matching SHA-256 inventories.
- [ ] One approved plan exists for each of the 20 questions and approved screening covers all 391 paragraphs.
- [ ] Humans checked exact offsets, provenance, entity identity, relation direction, and evidence sufficiency. Approved hops and relations reference approved supporting spans as required.
- [ ] Competing records and alternative paths have documented outcomes. The adjudication references and final statuses agree.
- [ ] Strict validation exits 0 and reports `complete: true`. Review the report alongside the semantic audit. Report agreement only from actual independent data under the agreed method.
- [ ] Retain the frozen submissions and final ledger for the later canonical mapping and experiment readiness steps.

## Preparation checks

Verified both workspaces through the validator in memory. Ran question and paragraph lookup, quote and exact search, progress, PowerShell copying and hashing, merge, and strict validation on local inputs or disposable copies as applicable. Strict validation returned exit 1 with zero records and incomplete coverage. Save, review, and adjudication behavior were checked through the existing synthetic test suite. The original reviewer workspaces were left intact.

