# MuSiQue smoke annotation workspace

Use `data/benchmarks/musique/v1.0/annotations/smoke_20/` for this pilot. The workspace is local and ignored by Git like the prepared dataset. Keep reviewer copies and the final ledger in controlled local storage.

| File | Use |
|---|---|
| `questions.json` | 20 pending question templates with exact question text, candidate occurrence pairs of paragraph index and ID, and empty proposed paths |
| `paragraph_tasks.json` | 391 pending evidence review tasks linked to 400 question occurrences |
| `blind_context.json` | Exact paragraph text, titles, IDs and hashes for blind graph review |
| `reviewers.json` and six empty JSONL files | Human submissions using the versioned schemas |
| `input_hashes.json` and `validation_report.json` | Input fingerprints and latest validation findings |

Give plan reviewers the question and context views. Give graph reviewers only the blind context and guidelines. They record mentions and relations against paragraph IDs in their independent copies. After independent review, a coordinator binds these records to applicable question occurrences using the task map and preserves the original author and provenance. All context paragraphs are candidates. Neither support flags nor decomposition answers are supplied in the review views.

From the repository root, validate a completed submission in PowerShell:

```powershell
.\apps\api\.venv\Scripts\python.exe .\apps\api\scripts\musique_annotations.py validate --require-complete
```

Omit `--require-complete` while drafting. The report lists pending coverage and validation errors. Preserve independent ledgers and compare them before assembling the final submission. To create a fresh workspace when the target directory is absent, run the same script with `prepare`. Preparation refuses to overwrite an existing workspace.

## Frontend assessment

The Next.js project has an answer workbench and reusable layout components. A browser annotation tool would need a separate route, local reviewer persistence, and conversion between browser UTF-16 indexes and the canonical Unicode code-point offsets. Start with the CLI. If reviewer friction warrants a UI, use question and paragraph panels, exact sentence selection with a quote preview, hop and entity/relation editors, and separate approval and disagreement views.
