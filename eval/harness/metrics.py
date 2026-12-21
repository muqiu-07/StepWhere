"""Pure deterministic metric functions for the StepWhere offline harness."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class MetricResult:
    numerator: int
    denominator: int
    value: float


def _split_normalize(value: str) -> str:
    compact = re.sub(r"\s+", "", value)
    return re.sub(r"([。；;，,、！？!?])\1+", r"\1", compact)


def _boundaries(steps: Sequence[str]) -> list[int]:
    boundaries: list[int] = []
    total = 0
    for step in steps[:-1]:
        total += len(_split_normalize(step))
        boundaries.append(total)
    return boundaries


def split_exact(
    predictions: Sequence[Sequence[str]],
    golds: Sequence[Sequence[str] | None],
) -> MetricResult | None:
    """Step-splitting exact rate (data_model §4.1).

    Numerator: samples whose normalized split-boundary set equals the gold
    boundary set. Denominator: samples with gold split boundaries; failed or
    empty predictions remain in the denominator. Returns ``None`` when the
    denominator is zero.
    """

    pairs = list(zip(predictions, golds))
    eligible = [
        (list(predicted), list(gold))
        for predicted, gold in pairs
        if gold is not None
    ]
    denominator = len(eligible)
    if denominator == 0:
        return None
    numerator = sum(
        1
        for predicted, gold in eligible
        if predicted
        and gold
        and _boundaries(predicted) == _boundaries(gold)
    )
    return MetricResult(numerator, denominator, numerator / denominator)


def k_hit(
    predictions: Sequence[int | None],
    golds: Sequence[int | None],
) -> MetricResult | None:
    """First-error k hit rate (data_model §4.2).

    Numerator: gold-error samples where predicted ``k`` equals gold ``k``.
    Denominator: samples with non-null gold ``k``; a missing prediction stays
    in the denominator and is a miss. Returns ``None`` when the denominator is
    zero.
    """

    eligible = [
        (predicted, gold)
        for predicted, gold in zip(predictions, golds)
        if gold is not None
    ]
    denominator = len(eligible)
    if denominator == 0:
        return None
    numerator = sum(1 for predicted, gold in eligible if predicted == gold)
    return MetricResult(numerator, denominator, numerator / denominator)


def type_hit(
    predicted_ks: Sequence[int | None],
    predicted_types: Sequence[str | None],
    gold_ks: Sequence[int | None],
    gold_types: Sequence[str | None],
) -> MetricResult | None:
    """Error-type agreement among k hits (data_model §4.2b).

    Numerator: samples whose predicted ``k`` hits gold and whose predicted
    error type also equals gold type. Denominator: samples whose predicted
    ``k`` hits gold; this metric never includes k misses. Returns ``None`` when
    the denominator is zero.
    """

    eligible = [
        (predicted_type, gold_type)
        for predicted_k, predicted_type, gold_k, gold_type in zip(
            predicted_ks, predicted_types, gold_ks, gold_types
        )
        if gold_k is not None and predicted_k == gold_k
    ]
    denominator = len(eligible)
    if denominator == 0:
        return None
    numerator = sum(
        1
        for predicted_type, gold_type in eligible
        if predicted_type is not None and predicted_type == gold_type
    )
    return MetricResult(numerator, denominator, numerator / denominator)


def false_positive(
    predicted_ks: Sequence[int | None],
    gold_ks: Sequence[int | None],
) -> MetricResult | None:
    """False-positive rate on gold-correct samples (data_model §4.3).

    Numerator: samples with null gold first error but a non-null predicted
    ``k``. Denominator: all samples with null gold first error. Returns
    ``None`` when the denominator is zero.
    """

    eligible = [
        predicted_k
        for predicted_k, gold_k in zip(predicted_ks, gold_ks)
        if gold_k is None
    ]
    denominator = len(eligible)
    if denominator == 0:
        return None
    numerator = sum(1 for predicted_k in eligible if predicted_k is not None)
    return MetricResult(numerator, denominator, numerator / denominator)
