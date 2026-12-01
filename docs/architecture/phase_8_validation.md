# Phase 8 validation report

**Status:** Phase 8 implementation and automated validation are complete. Work stops here;
Phase 9 has not started.

## Architecture and compatibility

- Phase 7 `ANSWER` remains an answer-ready handoff. Phase 8 is the only layer that returns
  `ANSWER_RELEASED` after every required claim and citation passes.
- Generation consumes only a canonical AGRA run ID. The server reloads the persisted request,
  externally supplied plan, handoff, Phase 6 result IDs, and canonical spans. It never retrieves
  more evidence.
- Migration `0006` stores a compact nullable handoff envelope and creates answer/audit tables.
  Migration `0007` adds same-answer composite links. Migration `0008` gives evidence rows a
  Phase 8 row key because canonical Phase 5 evidence IDs can recur across answers.
- Migrations preserve stored data; historical AGRA rows remain unchanged. Revision `0008` backfills
  a row key before replacing the Phase 8 evidence table primary key, retaining canonical evidence
  identifiers as references. Development database head is `0008`.
- Phase 1–7 research files and their mathematical definitions were preserved. The Phase 7
  compatibility edits are limited to the nullable handoff persistence bridge and its API
  lifecycle wiring.

## Implemented API

- `POST /api/v1/answers/generate` — accepts an AGRA run ID and optional `Idempotency-Key` header.
- `POST /api/v1/answers/verify` — re-resolves stored citation spans and appends a verification
  audit event without mutating the original answer record.
- `GET /api/v1/answers`, `/{answer_id}`, `/{answer_id}/claims`, `/{answer_id}/citations`, and
  `/{answer_id}/trace`.
- `GET /api/v1/answers/config` and `/health`.

The default provider is unavailable. A deterministic mock is available for tests, and an optional
OpenAI-compatible provider is configured only when explicitly enabled. No provider credential,
paid service, token cost, or benchmark result is assumed.

## Test and check results

| Check | Result |
| --- | --- |
| Backend test suite | 78 passed |
| Ruff application, tests, and migrations | Passed |
| Mypy application | Passed; 60 source files checked |
| Alembic current/head | `0008 (head)` |
| Alembic model comparison | `No new upgrade operations detected` |
| Apply migrations to development PostgreSQL | Passed through `0008` |
| Alembic offline SQL generation | Passed for the complete chain through `0008` |
| Frontend ESLint | Passed |
| Frontend strict TypeScript | Passed |
| Frontend production build | Passed; `/` and `/_not-found` generated |
| `git diff --check` | Passed |

Backend commands were run from `D:\NeuroGraph-RAG\apps\api`; frontend and Git commands
were run from `D:\NeuroGraph-RAG`:

```powershell
.\.venv\Scripts\ruff.exe format app tests ..\..\infrastructure\migrations\versions\0006_add_answer_engine.py ..\..\infrastructure\migrations\versions\0007_enforce_answer_tenant_links.py ..\..\infrastructure\migrations\versions\0008_scope_answer_evidence_ids.py
.\.venv\Scripts\ruff.exe check app tests ..\..\infrastructure\migrations\versions\0006_add_answer_engine.py ..\..\infrastructure\migrations\versions\0007_enforce_answer_tenant_links.py ..\..\infrastructure\migrations\versions\0008_scope_answer_evidence_ids.py
.\.venv\Scripts\pytest.exe -q
.\.venv\Scripts\mypy.exe app
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\alembic.exe heads
.\.venv\Scripts\alembic.exe check
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe upgrade head --sql
pnpm --filter @neurograph/web lint
pnpm --filter @neurograph/web typecheck
pnpm --filter @neurograph/web build
git diff --check
```

## Integration boundaries and pending checks

- API contract/lifecycle tests cover config, unavailable dependency behavior, and rejection of
  caller-supplied evidence. The full Phase 7 → Phase 8 database integration was not exercised:
  this workspace has no published snapshot/graph assertion/Phase 6 result/answer-ready run fixture
  to consume end to end.
- Real provider calls, provider timeouts, and paid-provider cost behavior remain untested because
  no provider is configured. The mock provider and bounded retry path are tested.
- Browser rendering and interactive citation inspection require manual browser verification.
- Hosted CI was not run. Phase 8 changes are uncommitted; no commit or push was made.
- Optional MLflow and research/AI extras were not installed or tested because Phase 8 does not
  require them.
- No dataset annotation or benchmark evaluation was run. The lexical verifier and all
  thresholds remain uncalibrated and do not establish semantic entailment.

## Known limitations

- The deterministic baseline checks explicit relation cues, endpoints, polarity, and selected
  temporal qualifiers. It can miss paraphrases and complex scope and can conservatively abstain.
- The current claim planner emits one claim per required planned relation. It does not generate
  unplanned synthesis or infer missing intermediate facts.
- A repeated request is idempotent only when the caller supplies the same `Idempotency-Key`; each
  request without that header creates a new immutable answer record.
- Source-span offsets and exact excerpts are verified against canonical original text, but no
  page number or external citation URL is synthesized.
