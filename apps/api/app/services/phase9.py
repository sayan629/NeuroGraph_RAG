"""Phase 9 benchmark contracts and analysis utilities.

This module intentionally does not call a model, retrieve evidence, or infer missing labels.
It prepares user-supplied dataset files and analyzes recorded experiment observations only.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import re
import statistics
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

DatasetName = Literal["musique", "2wikimultihopqa", "hotpotqa"]
SPLITS = {"train", "dev", "validation", "test"}


@dataclass(frozen=True)
class BenchmarkExample:
    example_id: str
    dataset: str
    split: str
    question: str
    answer: str | None
    answer_aliases: tuple[str, ...]
    supporting_documents: tuple[str, ...]
    supporting_facts: tuple[tuple[str, int], ...]
    context_documents: tuple[tuple[str, str], ...]
    raw: dict[str, Any]


@dataclass(frozen=True)
class DatasetManifest:
    dataset: str
    version: str
    split: str
    source_path: str
    sha256: str
    byte_count: int
    example_count: int
    example_ids_sha256: str
    preprocessing_version: str = "phase9-adapter-v1"


BASELINES: dict[str, dict[str, str]] = {
    "E1": {"name": "Fixed Dense RAG", "fidelity": "adapted", "requires": "Phase 4 dense service"},
    "E2": {
        "name": "Hybrid Dense + BM25 RAG",
        "fidelity": "adapted",
        "requires": "Phase 4 hybrid service",
    },
    "E3": {
        "name": "Graph-based retrieval",
        "fidelity": "adapted",
        "requires": "Phase 5 graph service",
    },
    "E4": {
        "name": "Evidence-based adaptive stopping",
        "fidelity": "proxy until method frozen",
        "requires": "Frozen stopping comparator",
    },
    "E5": {
        "name": "Evidence verification baseline",
        "fidelity": "adapted",
        "requires": "Phase 6 verifier",
    },
    "E6": {
        "name": "AGRA without source-span verification",
        "fidelity": "project implementation",
        "requires": "Phase 7 paired replay",
    },
    "E7": {
        "name": "AGRA with source-span verification",
        "fidelity": "project implementation",
        "requires": "Phase 7 paired replay",
    },
}

ABLATIONS: dict[str, str] = {
    "A1": "Disable graph expansion only; hold all other policy/configuration fixed.",
    "A2": "Disable source-span verification in the paired replay arm.",
    "A3": "Enable source-span verification; reference arm for A2.",
    "A4": "Disable contradiction assessment only, if a supported explicit switch exists.",
    "A5": "Replace adaptive stopping with a preregistered fixed depth; preserve budgets.",
    "A6": "Disable independent-source assessment only, if a supported explicit switch exists.",
    "A7": "Sweep explicitly enumerated retrieval budgets; do not tune on test outcomes.",
}


def _read_rows(path: Path, dataset: str) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".jsonl", ".ndjson"} or dataset == "musique":
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        rows = json.loads(text)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Dataset file must contain a list of JSON objects")
    return rows


def _documents(dataset: str, row: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    docs: list[tuple[str, str]] = []
    if dataset == "musique":
        for paragraph in row.get("paragraphs", []):
            if isinstance(paragraph, dict):
                title = paragraph.get("title")
                body = paragraph.get("paragraph_text")
                if isinstance(title, str) and isinstance(body, str):
                    docs.append((title, body))
    else:
        for context in row.get("context", []):
            if isinstance(context, (list, tuple)) and len(context) == 2:
                title, sentences = context
                if (
                    isinstance(title, str)
                    and isinstance(sentences, list)
                    and all(isinstance(sentence, str) for sentence in sentences)
                ):
                    docs.append((title, " ".join(sentences)))
    return tuple(docs)


def load_dataset(
    path: Path, dataset: DatasetName, split: str
) -> tuple[list[BenchmarkExample], DatasetManifest]:
    """Load an official-format split from a configured local path; never downloads data."""
    if split not in SPLITS:
        raise ValueError(f"Unsupported split: {split}")
    raw_rows = _read_rows(path, dataset)
    examples: list[BenchmarkExample] = []
    ids: set[str] = set()
    for index, raw in enumerate(raw_rows):
        raw_id = raw.get("id") if dataset == "musique" else raw.get("_id")
        question = raw.get("question")
        if not isinstance(raw_id, (str, int)) or not str(raw_id).strip():
            raise ValueError(f"Missing stable example ID at row {index}")
        example_id = str(raw_id)
        if example_id in ids:
            raise ValueError(f"Duplicate example ID: {example_id}")
        ids.add(example_id)
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"Missing question for {example_id}")
        answer = raw.get("answer")
        if answer is not None and not isinstance(answer, str):
            raise ValueError(f"Invalid answer for {example_id}")
        if dataset == "musique":
            aliases = raw.get("answer_aliases", [])
            supporting = tuple(
                str(p["title"])
                for p in raw.get("paragraphs", [])
                if isinstance(p, dict)
                and p.get("is_supporting") is True
                and isinstance(p.get("title"), str)
            )
            facts: tuple[tuple[str, int], ...] = ()
        else:
            aliases = []
            facts_list: list[tuple[str, int]] = []
            raw_facts = raw.get("supporting_facts", [])
            if not isinstance(raw_facts, list):
                raise ValueError(f"Invalid supporting_facts for {example_id}")
            for fact in raw_facts:
                if (
                    not isinstance(fact, (list, tuple))
                    or len(fact) != 2
                    or not isinstance(fact[0], str)
                    or not isinstance(fact[1], int)
                    or fact[1] < 0
                ):
                    raise ValueError(f"Invalid supporting fact for {example_id}")
                facts_list.append((fact[0], fact[1]))
            facts = tuple(facts_list)
            supporting = tuple(dict.fromkeys(title for title, _ in facts))
        if not isinstance(aliases, list) or any(not isinstance(item, str) for item in aliases):
            raise ValueError(f"Invalid answer aliases for {example_id}")
        examples.append(
            BenchmarkExample(
                example_id=example_id,
                dataset=dataset,
                split=split,
                question=question,
                answer=answer,
                answer_aliases=tuple(aliases),
                supporting_documents=supporting,
                supporting_facts=facts,
                context_documents=_documents(dataset, raw),
                raw=raw,
            )
        )
    content = path.read_bytes()
    id_bytes = "\n".join(sorted(ids)).encode()
    manifest = DatasetManifest(
        dataset=dataset,
        version="unspecified: freeze upstream release before experiments",
        split=split,
        source_path=str(path.resolve()),
        sha256=hashlib.sha256(content).hexdigest(),
        byte_count=len(content),
        example_count=len(examples),
        example_ids_sha256=hashlib.sha256(id_bytes).hexdigest(),
    )
    return examples, manifest


def validate_split_disjointness(splits: dict[str, list[BenchmarkExample]]) -> None:
    """Fail on example-ID overlap; document overlap is recorded, not assumed to be leakage."""
    seen: dict[str, str] = {}
    for split, examples in splits.items():
        for example in examples:
            if example.example_id in seen:
                raise ValueError(
                    f"Example {example.example_id} occurs in {seen[example.example_id]} and {split}"
                )
            seen[example.example_id] = split


def sample_manifest(examples: list[BenchmarkExample], count: int, seed: int) -> list[str]:
    if count < 0 or count > len(examples):
        raise ValueError("Sample size must be between zero and dataset size")
    return sorted(item.example_id for item in random.Random(seed).sample(examples, count))


def validate_dataset_integrity(examples: list[BenchmarkExample]) -> dict[str, Any]:
    """Return auditable structural counts; unavailable annotations stay unavailable."""
    invalid_support: list[str] = []
    missing_answers: list[str] = []
    for example in examples:
        available_titles = {title for title, _ in example.context_documents}
        invalid = not set(example.supporting_documents).issubset(available_titles)
        raw_context = example.raw.get("context", [])
        for title, sentence_index in example.supporting_facts:
            sentence_count = next(
                (
                    len(sentences)
                    for context in raw_context
                    if isinstance(context, (list, tuple))
                    and len(context) == 2
                    and context[0] == title
                    and isinstance(context[1], list)
                    for sentences in (context[1],)
                ),
                None,
            )
            invalid = invalid or sentence_count is None or sentence_index >= sentence_count
        if invalid:
            invalid_support.append(example.example_id)
        if example.answer is None:
            missing_answers.append(example.example_id)
    return {
        "example_count": len(examples),
        "unique_id_count": len({row.example_id for row in examples}),
        "missing_answer_ids": missing_answers,
        "invalid_support_document_ids": invalid_support,
        "source_span_annotations": "unavailable_from_adapter",
    }


def corpus_manifest(examples: list[BenchmarkExample], *, corpus_setting: str) -> dict[str, Any]:
    """Build a deterministic paragraph manifest for the selected split only."""
    if corpus_setting not in {"provided_context", "open_corpus"}:
        raise ValueError("corpus_setting must be provided_context or open_corpus")
    if corpus_setting == "open_corpus":
        raise ValueError("Open-corpus manifest requires an independently supplied corpus snapshot")
    documents: dict[str, dict[str, Any]] = {}
    for example in examples:
        for title, text in example.context_documents:
            segments = [text]
            if example.dataset != "musique":
                segments = next(
                    (
                        list(context[1])
                        for context in example.raw.get("context", [])
                        if isinstance(context, (list, tuple))
                        and len(context) == 2
                        and context[0] == title
                        and isinstance(context[1], list)
                    ),
                    [text],
                )
            content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
            document_id = hashlib.sha256(f"{title}\0{content_hash}".encode()).hexdigest()
            item = documents.setdefault(
                document_id,
                {
                    "document_id": document_id,
                    "title": title,
                    "text": text,
                    "source_segments": segments,
                    "content_sha256": content_hash,
                    "source_example_ids": [],
                },
            )
            if example.example_id not in item["source_example_ids"]:
                item["source_example_ids"].append(example.example_id)
    ordered = sorted(documents.values(), key=lambda item: item["document_id"])
    return {
        "schema_version": "phase9-corpus-manifest-v1",
        "corpus_setting": corpus_setting,
        "split": examples[0].split if examples else None,
        "document_count": len(ordered),
        "chunk_count": None,
        "chunk_count_status": "not_chunked_by_adapter",
        "embedding_model": None,
        "bm25_configuration": None,
        "graph_configuration": None,
        "verification_configuration": None,
        "documents": ordered,
    }


def validate_experiment_configuration(config: dict[str, Any]) -> None:
    required = {
        "experiment_id",
        "dataset",
        "dataset_version",
        "split",
        "corpus_snapshot",
        "seed",
        "metrics",
    }
    missing = sorted(required - config.keys())
    if missing:
        raise ValueError(f"Missing required experiment configuration fields: {', '.join(missing)}")
    if config["split"] not in SPLITS:
        raise ValueError("Experiment split must be train, dev, validation, or test")
    if not isinstance(config["seed"], int):
        raise ValueError("Experiment seed must be an integer")


def normalize_answer(value: str) -> str:
    value = value.lower()
    value = re.sub(r"\b(a|an|the)\b", " ", value)
    return " ".join(re.sub(r"[^\w\s]", " ", value).split())


def answer_exact_match(prediction: str, references: tuple[str, ...] | list[str]) -> float | None:
    if not references:
        return None
    candidate = normalize_answer(prediction)
    return float(any(candidate == normalize_answer(ref) for ref in references))


def answer_token_f1(prediction: str, references: tuple[str, ...] | list[str]) -> float | None:
    if not references:
        return None
    predicted = normalize_answer(prediction).split()
    best = 0.0
    for reference in references:
        gold = normalize_answer(reference).split()
        overlap = sum((Counter(predicted) & Counter(gold)).values())
        if not predicted or not gold:
            score = float(predicted == gold)
        elif not overlap:
            score = 0.0
        else:
            precision, recall = overlap / len(predicted), overlap / len(gold)
            score = 2 * precision * recall / (precision + recall)
        best = max(best, score)
    return best


def set_quality(predicted: set[str], gold: set[str]) -> dict[str, float | None]:
    if not gold:
        return {"precision": None, "recall": None, "f1": None}
    tp = len(predicted & gold)
    precision = tp / len(predicted) if predicted else 0.0
    recall = tp / len(gold)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def citation_metrics(
    cited: set[str], supported: set[str], gold_citations: set[str]
) -> dict[str, float | None]:
    """Cited spans are supported only when included in the supplied adjudicated support set."""
    citation = set_quality(cited, gold_citations)
    support = set_quality(cited & supported, cited)
    return {
        "citation_precision": citation["precision"],
        "citation_recall": citation["recall"],
        "citation_coverage": len(cited & supported) / len(gold_citations)
        if gold_citations
        else None,
        "claim_support_precision": support["precision"],
        "unsupported_claim_rate": (len(cited - supported) / len(cited)) if cited else None,
    }


def abstention_metrics(abstained: list[bool], unanswerable: list[bool]) -> dict[str, float | None]:
    if len(abstained) != len(unanswerable):
        raise ValueError("Abstention and answerability arrays must have equal length")
    tp = sum(a and u for a, u in zip(abstained, unanswerable, strict=True))
    fp = sum(a and not u for a, u in zip(abstained, unanswerable, strict=True))
    fn = sum(not a and u for a, u in zip(abstained, unanswerable, strict=True))
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None
    )
    answerable = sum(not item for item in unanswerable)
    coverage = (
        sum(not a and not u for a, u in zip(abstained, unanswerable, strict=True)) / answerable
        if answerable
        else None
    )
    return {
        "abstention_precision": precision,
        "abstention_recall": recall,
        "abstention_f1": f1,
        "answerable_coverage": coverage,
    }


def evidence_metrics(
    retrieved: set[str],
    gold_support: set[str],
    *,
    valid_spans: list[bool] | None = None,
    complete_witnesses: list[bool] | None = None,
    contradiction_detected: list[bool] | None = None,
    gold_contradictions: list[bool] | None = None,
) -> dict[str, float | None]:
    quality = set_quality(retrieved, gold_support)
    result: dict[str, float | None] = {
        "evidence_precision": quality["precision"],
        "evidence_coverage_recall": quality["recall"],
        "evidence_f1": quality["f1"],
        "source_span_validity_rate": (sum(valid_spans) / len(valid_spans) if valid_spans else None),
        "complete_witness_rate": (
            sum(complete_witnesses) / len(complete_witnesses) if complete_witnesses else None
        ),
    }
    if (contradiction_detected is None) != (gold_contradictions is None):
        raise ValueError("Contradiction predictions and labels must be supplied together")
    if contradiction_detected is not None and gold_contradictions is not None:
        result.update(binary_metrics(contradiction_detected, gold_contradictions, "contradiction"))
    return result


def binary_metrics(predicted: list[bool], gold: list[bool], prefix: str) -> dict[str, float | None]:
    if len(predicted) != len(gold):
        raise ValueError("Binary prediction and gold arrays must have equal length")
    tp = sum(p and g for p, g in zip(predicted, gold, strict=True))
    fp = sum(p and not g for p, g in zip(predicted, gold, strict=True))
    fn = sum(not p and g for p, g in zip(predicted, gold, strict=True))
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None
    )
    return {f"{prefix}_precision": precision, f"{prefix}_recall": recall, f"{prefix}_f1": f1}


def risk_coverage_curve(
    confidences: list[float], correct: list[bool]
) -> list[dict[str, float | int]]:
    """Risk=error rate among accepted examples; sort by descending supplied confidence."""
    if len(confidences) != len(correct) or any(not 0 <= value <= 1 for value in confidences):
        raise ValueError("Confidence and correctness arrays must align and confidence be in [0,1]")
    ordered = sorted(zip(confidences, correct, strict=True), key=lambda item: item[0], reverse=True)
    rows = []
    errors = 0
    for index, (_, is_correct) in enumerate(ordered, start=1):
        errors += not is_correct
        rows.append({"accepted": index, "coverage": index / len(ordered), "risk": errors / index})
    return rows


def summarize_numeric(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {"n": 0, "mean": None, "sample_sd": None, "median": None, "q1": None, "q3": None}
    ordered = sorted(values)

    def quantile(probability: float) -> float:
        location = (len(ordered) - 1) * probability
        lower = math.floor(location)
        upper = math.ceil(location)
        return ordered[lower] + (ordered[upper] - ordered[lower]) * (location - lower)

    return {
        "n": len(values),
        "mean": statistics.mean(values),
        "sample_sd": statistics.stdev(values) if len(values) > 1 else None,
        "median": statistics.median(values),
        "q1": quantile(0.25),
        "q3": quantile(0.75),
    }


def paired_replay_eligibility(record: dict[str, Any]) -> tuple[bool, str | None]:
    """Apply the Phase 7 matched-candidate replay gate without repairing mismatches."""
    if record.get("candidate_stream_matched") is not True:
        return False, "candidate_stream_mismatch_or_unreported"
    for key, label in (
        ("snapshot_match", "snapshot"),
        ("budget_match", "budget"),
        ("query_plan_match", "query_plan"),
    ):
        if record.get(key) is not True:
            suffix = "unreported" if key not in record else "mismatch"
            return False, f"{label}_{suffix}"
    return True, None


def paired_bootstrap_ci(
    differences: list[float],
    *,
    seed: int = 0,
    samples: int = 10_000,
    clusters: list[str] | None = None,
) -> dict[str, float | int | None]:
    if samples < 1:
        raise ValueError("samples must be positive")
    n = len(differences)
    if not n:
        return {"n": 0, "mean_difference": None, "ci95_low": None, "ci95_high": None}
    if clusters is not None and len(clusters) != n:
        raise ValueError("Cluster labels must align with paired differences")
    rng = random.Random(seed)
    if clusters is None:
        groups = [[value] for value in differences]
    else:
        grouped: dict[str, list[float]] = {}
        for label, value in zip(clusters, differences, strict=True):
            grouped.setdefault(label, []).append(value)
        groups = list(grouped.values())
    means = []
    for _ in range(samples):
        sample = rng.choices(groups, k=len(groups))
        means.append(
            sum(value for group in sample for value in group) / sum(len(group) for group in sample)
        )
    means.sort()
    return {
        "n": n,
        "mean_difference": statistics.mean(differences),
        "ci95_low": means[int(0.025 * samples)],
        "ci95_high": means[min(samples - 1, int(0.975 * samples))],
    }


def mcnemar_exact(left: list[bool], right: list[bool]) -> dict[str, float | int | None]:
    if len(left) != len(right):
        raise ValueError("Paired outcomes must have equal lengths")
    b = sum(a and not c for a, c in zip(left, right, strict=True))
    c = sum(not a and c for a, c in zip(left, right, strict=True))
    discordant = b + c
    if discordant == 0:
        p_value = 1.0 if left else None
    else:
        tail = sum(math.comb(discordant, k) for k in range(min(b, c) + 1)) / (2**discordant)
        p_value = min(1.0, 2 * tail)
    return {
        "n": len(left),
        "discordant_left_only": b,
        "discordant_right_only": c,
        "matched_odds_ratio": b / c if c else None,
        "p_value": p_value,
    }


def wilcoxon_signed_rank(differences: list[float]) -> dict[str, float | int | str | None]:
    """Two-sided signed-rank test, exact sign enumeration through 20 nonzero pairs."""
    nonzero = [(abs(value), value) for value in differences if value != 0]
    n = len(nonzero)
    if not n:
        return {
            "n": 0,
            "statistic": 0.0,
            "p_value": 1.0 if differences else None,
            "method": "no_nonzero_pairs",
        }
    ordered = sorted(range(n), key=lambda i: nonzero[i][0])
    ranks = [0.0] * n
    cursor = 0
    while cursor < n:
        end = cursor + 1
        while end < n and nonzero[ordered[end]][0] == nonzero[ordered[cursor]][0]:
            end += 1
        rank = (cursor + 1 + end) / 2
        for pos in range(cursor, end):
            ranks[ordered[pos]] = rank
        cursor = end
    positive = sum(rank for rank, (_, value) in zip(ranks, nonzero, strict=True) if value > 0)
    negative = sum(rank for rank, (_, value) in zip(ranks, nonzero, strict=True) if value < 0)
    statistic = min(positive, negative)
    if n <= 20:
        observed = abs(positive - negative)
        distribution = [0.0]
        for rank in ranks:
            distribution += [value + rank for value in distribution]
        p_value = sum(
            abs(sum(ranks) - 2 * value) >= observed - 1e-12 for value in distribution
        ) / len(distribution)
        method = "exact_sign_permutation_on_average_ranks"
    else:
        variance = sum(rank * rank for rank in ranks) / 4
        z = max(0.0, abs(positive - negative) - 0.5) / math.sqrt(variance) if variance else 0.0
        p_value = math.erfc(z / math.sqrt(2))
        method = "normal_approximation_with_continuity_correction"
    return {"n": n, "statistic": statistic, "p_value": p_value, "method": method}


def holm_adjust(p_values: dict[str, float]) -> dict[str, float]:
    if any(not 0 <= value <= 1 for value in p_values.values()):
        raise ValueError("p-values must lie in [0, 1]")
    ordered = sorted(p_values.items(), key=lambda item: item[1])
    adjusted: dict[str, float] = {}
    running = 0.0
    count = len(ordered)
    for index, (name, value) in enumerate(ordered):
        running = max(running, min(1.0, (count - index) * value))
        adjusted[name] = running
    return adjusted


def create_run_artifact(
    root: Path, config: dict[str, Any], rows: list[dict[str, Any]], status: str = "completed"
) -> Path:
    """Persist an immutable JSON run artifact; existing IDs are never overwritten."""
    run_id = str(uuid.uuid4())
    artifact = {
        "schema_version": "phase9-run-v1",
        "run_id": run_id,
        "created_at": datetime.now(UTC).isoformat(),
        "status": status,
        "repository_commit": _git_commit(root),
        "working_tree_dirty": _git_dirty(root),
        "configuration": config,
        "per_example_results": rows,
    }
    target = root / f"{run_id}.json"
    with target.open("x", encoding="utf-8", newline="") as output:
        json.dump(artifact, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write("\n")
    return target


def export_run(
    path: Path, *, csv_path: Path | None = None, markdown_path: Path | None = None
) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data["per_example_results"]
    if csv_path:
        keys = sorted({key for row in rows for key in row})
        with csv_path.open("x", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=keys)
            writer.writeheader()
            writer.writerows(rows)
    if markdown_path:
        content = [
            "# Phase 9 Run",
            "",
            f"- Run ID: `{data['run_id']}`",
            f"- Status: `{data['status']}`",
            f"- Examples: {len(rows)}",
            "",
            "No aggregate scores are inferred by this export.",
            "",
        ]
        with markdown_path.open("x", encoding="utf-8", newline="") as output:
            output.write("\n".join(content))


def _git_commit(root: Path) -> str | None:
    import subprocess

    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _git_dirty(root: Path) -> bool | None:
    import subprocess

    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"], cwd=root, check=True, capture_output=True, text=True
        )
        return bool(result.stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        return None
