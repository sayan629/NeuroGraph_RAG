import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class RankingMetrics:
    recall: float
    precision: float
    reciprocal_rank: float
    ndcg: float
    relevant_returned: int


def evaluate_ranking(
    ranked_ids: Sequence[str], relevance: Mapping[str, int], k: int
) -> RankingMetrics:
    if k < 1 or any(grade < 0 for grade in relevance.values()):
        raise ValueError("Use positive k and nonnegative grades")
    seen: set[str] = set()
    grades = []
    for identifier in ranked_ids[:k]:
        grades.append(relevance.get(identifier, 0) if identifier not in seen else 0)
        seen.add(identifier)
    relevant = sum(grade > 0 for grade in relevance.values())
    found = sum(grade > 0 for grade in grades)
    rr = next((1 / rank for rank, grade in enumerate(grades, 1) if grade > 0), 0.0)

    def gain(values: Sequence[int]) -> float:
        return sum((2**grade - 1) / math.log2(rank + 1) for rank, grade in enumerate(values, 1))

    ideal = gain(sorted(relevance.values(), reverse=True)[:k])
    return RankingMetrics(
        recall=found / relevant if relevant else 0,
        precision=found / k,
        reciprocal_rank=rr,
        ndcg=gain(grades) / ideal if ideal else 0,
        relevant_returned=found,
    )
