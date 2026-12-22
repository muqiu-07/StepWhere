#!/usr/bin/env python3
"""Offline evaluator for StepWhere local and model prediction paths.

Prediction reads only ``case``, ``reference_steps``, and
``student_raw_input``.  Gold is opened only after all predictions finish.
The default ``local`` mode never uses HTTP and forces local
split/align/localize rules regardless of API-key environment variables.
``model`` mode calls the production gateway once per fixture and reports
sanitized gateway statistics without writing files or database rows.
"""

from __future__ import annotations

import argparse
import json
import secrets
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from eval.harness.metrics import (  # noqa: E402
    MetricResult,
    false_positive,
    k_hit,
    split_exact,
    type_hit,
)
from server.engine.align import align_steps  # noqa: E402
from server.engine.localize import localize_steps  # noqa: E402
from server.engine.split import split_steps  # noqa: E402
from server import gateway  # noqa: E402
from server.schemas import Case, Step, now_iso  # noqa: E402


@dataclass
class Prediction:
    case_id: str
    split_contents: list[str]
    predicted_k: int | None
    predicted_type: str | None
    diagnosis_status: str
    model_trace: dict[str, str] = field(default_factory=dict)


def _fixture_paths() -> list[Path]:
    cases_root = REPO_ROOT / "eval" / "cases"
    if not cases_root.is_dir():
        return []
    return sorted(cases_root.glob("*/case.json"))


def _read_prediction_input(path: Path) -> tuple[Case, list[Step], str]:
    """Read only prediction inputs; never touch the fixture's gold object."""

    payload = json.loads(path.read_text(encoding="utf-8"))
    case = Case.model_validate(payload.get("case"))
    reference_steps = [
        Step.model_validate(item)
        for item in (payload.get("reference_steps") or [])
    ]
    raw_input = payload.get("student_raw_input")
    if not isinstance(raw_input, str):
        raise ValueError("student_raw_input must be a string")
    return case, reference_steps, raw_input


def _predict(path: Path, mode: str) -> Prediction:
    case, reference_steps, raw_input = _read_prediction_input(path)
    synthetic_attempt_id = f"attempt_{secrets.token_hex(6)}"
    try:
        student_steps = split_steps(
            raw_input, case.case_id, synthetic_attempt_id
        )
    except Exception:
        student_steps = []
    force_local = mode == "local"
    trace: dict[str, str] | None = {} if mode == "model" else None
    align = align_steps(
        student_steps,
        reference_steps,
        synthetic_attempt_id,
        case.case_id,
        force_local=force_local,
        trace=trace,
    )
    diagnosis_status, first_error = localize_steps(
        align,
        student_steps,
        reference_steps,
        case.case_id,
        force_local=force_local,
        trace=trace,
    )
    return Prediction(
        case_id=case.case_id,
        split_contents=[step.content for step in student_steps],
        predicted_k=None if first_error is None else first_error.k,
        predicted_type=None if first_error is None else first_error.error_type,
        diagnosis_status=diagnosis_status,
        model_trace=dict(trace or {}),
    )


def _read_gold(path: Path) -> tuple[list[str] | None, int | None, str | None]:
    """Read gold only after prediction, for scoring and report labels."""

    payload = json.loads(path.read_text(encoding="utf-8"))
    gold = payload.get("gold")
    if not isinstance(gold, dict):
        return None, None, None
    raw_steps = gold.get("student_steps")
    gold_contents: list[str] | None = None
    if isinstance(raw_steps, list):
        contents = [
            item.get("content")
            for item in raw_steps
            if isinstance(item, dict)
        ]
        if len(contents) == len(raw_steps) and all(
            isinstance(content, str) for content in contents
        ):
            gold_contents = contents
    first_error = gold.get("first_error")
    if first_error is None:
        return gold_contents, None, None
    if not isinstance(first_error, dict):
        return gold_contents, None, None
    gold_k = first_error.get("k")
    gold_type = first_error.get("error_type")
    return (
        gold_contents,
        gold_k if isinstance(gold_k, int) and not isinstance(gold_k, bool) else None,
        gold_type if isinstance(gold_type, str) else None,
    )


def _metric_rate(metric: MetricResult | None) -> str:
    if metric is None:
        return "不可计算（分母 0）"
    return f"{metric.numerator}/{metric.denominator} = {metric.value:.2%}"


def _yes_no(value: bool | None, *, excluded: bool = False) -> str:
    if excluded or value is None:
        return "排除"
    return "是" if value else "否"


def _display_optional(value: object) -> str:
    return "null" if value is None else str(value)


def _build_report(
    paths: list[Path],
    predictions: list[Prediction],
    *,
    mode: str = "local",
    model_stats: dict[str, dict[str, Any]] | None = None,
) -> str:
    golds = [_read_gold(path) for path in paths]
    gold_split = [item[0] for item in golds]
    gold_ks = [item[1] for item in golds]
    gold_types = [item[2] for item in golds]

    predicted_splits = [item.split_contents for item in predictions]
    predicted_ks = [item.predicted_k for item in predictions]
    predicted_types = [item.predicted_type for item in predictions]

    split_metric = split_exact(predicted_splits, gold_split)
    k_metric = k_hit(predicted_ks, gold_ks)
    type_metric = type_hit(predicted_ks, predicted_types, gold_ks, gold_types)
    fp_metric = false_positive(predicted_ks, gold_ks)

    split_excluded = [
        predictions[index].case_id
        for index, gold in enumerate(gold_split)
        if gold is None
    ]
    localize_excluded = [
        predictions[index].case_id
        for index, gold_k in enumerate(gold_ks)
        if gold_k is None
    ]
    type_excluded = [
        predictions[index].case_id
        for index, (predicted_k, gold_k) in enumerate(
            zip(predicted_ks, gold_ks)
        )
        if gold_k is None or predicted_k != gold_k
    ]
    false_positive_excluded = [
        predictions[index].case_id
        for index, gold_k in enumerate(gold_ks)
        if gold_k is not None
    ]

    lines = [
        "# StepWhere 离线评测报告",
        "",
        f"- 引擎模式：{mode}",
        f"- 生成时间：{now_iso()}",
        f"- 评估总数 n：{len(paths)}",
        (
            "- 步骤切分评测数 n："
            f"{0 if split_metric is None else split_metric.denominator}"
            f"；命中数：{0 if split_metric is None else split_metric.numerator}"
        ),
        (
            "- 首错 localize 评测数 n："
            f"{0 if k_metric is None else k_metric.denominator}"
            f"；k 命中数：{0 if k_metric is None else k_metric.numerator}"
        ),
        f"- k 命中率：{_metric_rate(k_metric)}",
        (
            "- 类型一致率："
            f"分母 n_k_hit={0 if type_metric is None else type_metric.denominator}"
            f"，分子={0 if type_metric is None else type_metric.numerator}；"
            f"{_metric_rate(type_metric)}"
        ),
        f"- 误报率：{_metric_rate(fp_metric)}",
        f"- 步骤切分指标：{_metric_rate(split_metric)}",
        "",
        "## 逐例结果",
        "",
        (
            "| case_id | split_ok | gold_k | pred_k | k_hit | gold_type | "
            "pred_type | type_hit | 诊断状态 |"
        ),
        "|---|---|---:|---:|---|---|---|---|---|",
    ]

    for index, prediction in enumerate(predictions):
        gold = gold_split[index]
        sample_split = split_exact([prediction.split_contents], [gold])
        split_ok = (
            None
            if sample_split is None
            else sample_split.numerator == 1
        )
        gold_k = gold_ks[index]
        predicted_k = prediction.predicted_k
        k_result = (
            None
            if gold_k is None
            else predicted_k == gold_k
        )
        type_result = (
            None
            if gold_k is None or predicted_k != gold_k
            else prediction.predicted_type == gold_types[index]
        )
        lines.append(
            "| "
            + " | ".join(
                [
                    prediction.case_id,
                    _yes_no(split_ok, excluded=gold is None),
                    _display_optional(gold_k),
                    _display_optional(predicted_k),
                    _yes_no(k_result),
                    _display_optional(gold_types[index]),
                    _display_optional(prediction.predicted_type),
                    _yes_no(type_result),
                    prediction.diagnosis_status,
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## 排除项列表",
            "",
            f"- 切分评测排除：{', '.join(split_excluded) if split_excluded else '无'}",
            (
                "- 首错定位排除（金标 first_error=null）："
                f"{', '.join(localize_excluded) if localize_excluded else '无'}"
            ),
            (
                "- 类型一致率排除（k 未命中或金标无首错）："
                f"{', '.join(type_excluded) if type_excluded else '无'}"
            ),
            (
                "- 误报率排除（金标存在首错）："
                f"{', '.join(false_positive_excluded) if false_positive_excluded else '无'}"
            ),
            "",
            "## 基线口径说明",
            "",
            (
                "切分在 P1 为按行确定性规则，指标 1 不体现语义切分能力；"
                "本地对齐仅识别与参考文本不一致的步骤，无法识别同义改写中的错误"
            ),
            "",
            "本报告是离线工程基线，不代表真实用户效果；全文只读，未写入任何文件。",
        ]
    )
    if mode == "model":
        align_paths = Counter(
            prediction.model_trace.get("align", "not_recorded")
            for prediction in predictions
        )
        localize_paths = Counter(
            prediction.model_trace.get("localize", "not_recorded")
            for prediction in predictions
        )
        lines.extend(
            [
                "",
                "## 模型调用统计",
                "",
                (
                    "- align 路径：model="
                    f"{align_paths.get('model', 0)}，fallback_local="
                    f"{align_paths.get('fallback_local', 0)}"
                ),
                (
                    "- localize 路径：model="
                    f"{localize_paths.get('model', 0)}，fallback_local="
                    f"{localize_paths.get('fallback_local', 0)}，"
                    f"skipped_align_failed="
                    f"{localize_paths.get('skipped_align_failed', 0)}"
                ),
            ]
        )
        for prompt_name in gateway.PROMPT_NAMES:
            stat = (model_stats or {}).get(
                prompt_name,
                {"calls": 0, "ok": 0, "failures": {}},
            )
            failures = json.dumps(
                stat.get("failures", {}),
                ensure_ascii=False,
                sort_keys=True,
            )
            lines.append(
                f"- {prompt_name}：calls={stat.get('calls', 0)}，"
                f"ok={stat.get('ok', 0)}，failures={failures}"
            )
        lines.extend(
            [
                "",
                "## 逐例路径",
                "",
                "| case_id | align | localize |",
                "|---|---|---|",
            ]
        )
        for prediction in predictions:
            lines.append(
                f"| {prediction.case_id} | "
                f"{prediction.model_trace.get('align', 'not_recorded')} | "
                f"{prediction.model_trace.get('localize', 'not_recorded')} |"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="StepWhere offline harness")
    parser.add_argument(
        "--mode",
        choices=("local", "model"),
        default="local",
        help="prediction path; local is the default",
    )
    args = parser.parse_args(argv)
    if args.mode == "model" and not gateway.model_enabled():
        print(
            "DEEPSEEK_API_KEY is required for --mode model",
            file=sys.stderr,
        )
        return 2
    if args.mode == "model":
        gateway.reset_stats()
    paths = _fixture_paths()
    predictions: list[Prediction] = []
    for path in paths:
        try:
            predictions.append(_predict(path, args.mode))
        except Exception as exc:
            fixture_case_id = path.parent.name
            predictions.append(
                Prediction(
                    case_id=fixture_case_id,
                    split_contents=[],
                    predicted_k=None,
                    predicted_type=None,
                    diagnosis_status=f"prediction_error:{type(exc).__name__}",
                )
            )
    model_stats = gateway.stats_snapshot() if args.mode == "model" else None
    print(
        _build_report(
            paths,
            predictions,
            mode=args.mode,
            model_stats=model_stats,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
