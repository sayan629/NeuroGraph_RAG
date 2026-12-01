"""Run a labeled retrieval experiment against the local versioned API."""

import argparse
import json
import random
import tomllib
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import httpx

from app.services.evaluation import evaluate_ranking


def run(config_path: Path, labels_path: Path, destination: Path) -> None:
    with config_path.open("rb") as source:
        config = tomllib.load(source)["retrieval"]
    method = config["method"]
    if method not in {"dense", "sparse", "hybrid"}:
        raise ValueError("Unknown retrieval method")
    questions = [
        json.loads(line)
        for line in labels_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    random.Random(config["seed"]).shuffle(questions)
    rows = []
    with httpx.Client(base_url=config["api_url"], timeout=120) as client:
        response = client.get("/api/v1/retrieval/config")
        response.raise_for_status()
        settings = response.json()
        for question in questions:
            start = perf_counter()
            response = client.post(
                f"/api/v1/retrieval/{method}",
                json={
                    "query": question["query"],
                    "snapshot_revision": config["snapshot_revision"],
                    "top_k": config["top_k"],
                },
            )
            elapsed = perf_counter() - start
            response.raise_for_status()
            result = response.json()
            if result["warnings"]:
                raise RuntimeError(f"Degraded retrieval for query {question['id']}")
            identifiers = [item[config["relevance_field"]] for item in result["results"]]
            metrics = evaluate_ranking(identifiers, question["relevance"], config["top_k"])
            rows.append(
                {
                    "query_id": question["id"],
                    "elapsed_seconds": elapsed,
                    "returned_ids": identifiers,
                    **asdict(metrics),
                }
            )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as output:
        json.dump({"configuration": config, "server_settings": settings, "results": rows}, output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("labels", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.config, args.labels, args.output)


if __name__ == "__main__":
    main()
