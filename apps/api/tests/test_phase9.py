import json

import pytest

from app.services.phase9 import (
    ABLATIONS,
    BASELINES,
    answer_exact_match,
    answer_token_f1,
    corpus_manifest,
    create_run_artifact,
    evidence_metrics,
    export_run,
    holm_adjust,
    load_dataset,
    mcnemar_exact,
    paired_bootstrap_ci,
    paired_replay_eligibility,
    risk_coverage_curve,
    sample_manifest,
    summarize_numeric,
    validate_dataset_integrity,
    validate_experiment_configuration,
    validate_split_disjointness,
    wilcoxon_signed_rank,
)


@pytest.mark.parametrize(
    "dataset,filename,content",
    [
        (
            "musique",
            "musique.jsonl",
            '{"id":"m1","question":"q","answer":"a","answer_aliases":["A"],"paragraphs":[{"title":"T","paragraph_text":"text","is_supporting":true}]}\n',
        ),
        (
            "2wikimultihopqa",
            "wiki.json",
            [
                {
                    "_id": "w1",
                    "question": "q",
                    "answer": "a",
                    "supporting_facts": [["T", 0]],
                    "context": [["T", ["text"]]],
                }
            ],
        ),
        (
            "hotpotqa",
            "hotpot.json",
            [
                {
                    "_id": "h1",
                    "question": "q",
                    "supporting_facts": [["T", 0]],
                    "context": [["T", ["text"]]],
                }
            ],
        ),
    ],
)
def test_dataset_adapters_preserve_ids_gold_and_context(tmp_path, dataset, filename, content):
    path = tmp_path / filename
    path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
    examples, manifest = load_dataset(path, dataset, "dev")
    assert examples[0].example_id in {"m1", "w1", "h1"}
    assert examples[0].context_documents == (("T", "text"),)
    assert manifest.example_count == 1
    assert len(manifest.sha256) == 64
    assert validate_dataset_integrity(examples)["invalid_support_document_ids"] == []
    assert sample_manifest(examples, 1, 9) == sample_manifest(examples, 1, 9)
    assert corpus_manifest(examples, corpus_setting="provided_context")["document_count"] == 1
    corpus = corpus_manifest(examples, corpus_setting="provided_context")
    assert corpus["documents"][0]["source_segments"] == ["text"]


def test_dataset_integrity_rejects_duplicate_ids_and_split_leakage(tmp_path):
    path = tmp_path / "rows.json"
    row = {"_id": "same", "question": "q", "answer": "a", "supporting_facts": [], "context": []}
    path.write_text(json.dumps([row, row]), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load_dataset(path, "hotpotqa", "dev")


def test_split_disjointness_and_open_corpus_guard(tmp_path):
    path = tmp_path / "rows.json"
    path.write_text(
        json.dumps(
            [{"_id": "same", "question": "q", "answer": "a", "supporting_facts": [], "context": []}]
        ),
        encoding="utf-8",
    )
    examples, _ = load_dataset(path, "hotpotqa", "dev")
    with pytest.raises(ValueError, match="occurs"):
        validate_split_disjointness({"train": examples, "test": examples})
    with pytest.raises(ValueError, match="independently supplied"):
        corpus_manifest(examples, corpus_setting="open_corpus")


def test_metrics_and_statistics_are_deterministic():
    assert answer_exact_match("The Cat!", ["cat"]) == 1.0
    assert answer_token_f1("cat black", ["cat white"]) == pytest.approx(0.5)
    assert paired_bootstrap_ci([1.0, 0.0], seed=7, samples=100) == paired_bootstrap_ci(
        [1.0, 0.0], seed=7, samples=100
    )
    assert mcnemar_exact([True, False], [False, True])["p_value"] == 1.0
    assert wilcoxon_signed_rank([1.0, -2.0, 3.0])["p_value"] is not None
    assert holm_adjust({"a": 0.01, "b": 0.04}) == {"a": 0.02, "b": 0.04}
    assert (
        evidence_metrics({"x"}, {"x", "y"}, valid_spans=[True])["evidence_coverage_recall"] == 0.5
    )
    assert risk_coverage_curve([0.9, 0.5], [True, False])[-1]["risk"] == 0.5
    assert summarize_numeric([1.0, 2.0, 3.0])["median"] == 2.0


def test_pair_eligibility_and_config_contracts():
    matched_pair = {
        "candidate_stream_matched": True,
        "snapshot_match": True,
        "budget_match": True,
        "query_plan_match": True,
    }
    assert paired_replay_eligibility(matched_pair) == (True, None)
    assert paired_replay_eligibility({"candidate_stream_matched": False})[0] is False
    config = {
        "experiment_id": "x",
        "dataset": "d",
        "dataset_version": "v",
        "split": "dev",
        "corpus_snapshot": "s",
        "seed": 1,
        "metrics": [],
    }
    validate_experiment_configuration(config)
    with pytest.raises(ValueError, match="Missing"):
        validate_experiment_configuration({})
    assert set(BASELINES) == {f"E{i}" for i in range(1, 8)}
    assert set(ABLATIONS) == {f"A{i}" for i in range(1, 8)}


def test_run_storage_and_exports_do_not_overwrite(tmp_path):
    run_path = create_run_artifact(tmp_path, {"seed": 1}, [{"id": "x", "em": 1.0}])
    data = json.loads(run_path.read_text(encoding="utf-8"))
    assert data["status"] == "completed"
    csv_path, md_path = tmp_path / "export.csv", tmp_path / "summary.md"
    export_run(run_path, csv_path=csv_path, markdown_path=md_path)
    assert "em" in csv_path.read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        export_run(run_path, csv_path=csv_path)
