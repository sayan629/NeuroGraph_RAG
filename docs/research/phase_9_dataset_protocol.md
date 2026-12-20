# Phase 9 Dataset and Corpus Protocol

## Upstream and licensing review

| Dataset | Official format and access notes | License/access note | Frozen version status |
|---|---|---|---|
| MuSiQue | Author repository releases JSONL train/dev/test for MuSiQue-Ans and MuSiQue-Full; fields include stable `id`, question, answer/aliases, answerability, paragraphs and supporting flags. | Author repo states dataset CC BY 4.0; it warns about leakage through seed single-hop datasets and provides dev/test seed-question IDs. Respect that exclusion if using those seeds. | No local files; exact release and SHA-256 required before a run. |
| 2WikiMultiHopQA | Author README documents JSON records with `_id`, question, answer (missing in test), `supporting_facts` as title/zero-based sentence index, `context`, `evidences`, type and entity IDs. | README directs test evaluation through authors and says test labels are withheld. Its README does not establish a dataset license; obtain/record applicable terms before use. | No local files; exact archive/revision and SHA-256 required. |
| HotpotQA | JSON records with `_id`, question, context, supporting facts, answer where available; distinguish distractor from fullwiki/open retrieval. | Official site states CC BY-SA 4.0 for dataset and processed Wikipedia. Test answers use official evaluation access. | No local files; exact split/release and SHA-256 required. |

Official sources: [MuSiQue data README](https://github.com/StonyBrookNLP/musique/blob/main/README.md),
[2Wiki author README](https://github.com/Alab-NII/2wikimultihop/blob/main/README.md), and
[HotpotQA official site](https://hotpotqa.github.io/). Recheck source terms for the selected frozen
release; an author-code license is not assumed to govern data.

## Adapter and integrity contract

`app.services.phase9.load_dataset(path, dataset, split)` parses local JSONL for MuSiQue and JSON
arrays for 2Wiki/HotpotQA, preserving each raw record and stable source ID. Dataset paths are
caller-configured and remain outside source-code directories. It does not download, recode labels,
create missing answers, or infer source spans. Duplicate IDs and malformed required fields fail
closed. Test rows lacking answers remain `answer=None`. `validate_split_disjointness` rejects
overlapping example IDs. Deterministic sampling uses the declared seed and stores sorted IDs.

The generated input manifest records file path, byte count, SHA-256, split, example count, ID digest,
and adapter version. The upstream release and annotation revision must also be written into the
experiment configuration. `validate_dataset_integrity` reports missing answers and supporting-title
mismatches; an empty metric denominator remains unavailable (`null`), not zero.

## Corpus handling and leakage

`corpus_manifest` supports benchmark-provided context only and gives each title/content pair a stable
SHA-256 ID while retaining full source text, source example IDs, and the source split. It does not
pretend that a supplied paragraph pool is open-corpus retrieval. Open-corpus mode requires a separate
externally prepared snapshot manifest and is rejected by this adapter. Never construct an index from
gold answers, decomposition answers, support labels, or test annotations. Record snapshot, document
and chunk counts, chunker, embedding model/version, BM25, graph extraction, verification and policy
configuration before baseline execution. Missing corpus/source annotations block those comparisons.

No benchmark files were found and no data was downloaded for Phase 9. Dataset adapter fixtures test
format behavior only; they are not dataset preparation or empirical evaluation.
