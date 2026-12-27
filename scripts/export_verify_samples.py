"""Export a constructed 12-case verify sample table.

Expected labels are fixed by construction before calling ``verify_rewrite``.
The samples are constructed, non-human rewrites and are not evaluation data.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from server.engine.split import split_steps  # noqa: E402
from server.engine.verify import verify_rewrite  # noqa: E402
from server.schemas import Case, Step  # noqa: E402


OUTPUT_PATH = REPO_ROOT / "docs" / "reviews" / "codex" / "r18-verify-samples.md"
TARGET_CASE_IDS = ("case_001", "case_005", "case_016", "case_017")
NOTICE = (
    "构造样本、非真人重写、仅 12 条；"
    "期望标签由构造方式预先决定，未按 verify 输出修改。"
)


def _fixture_by_case_id(case_id: str) -> dict:
    for fixture_path in sorted((REPO_ROOT / "eval" / "cases").glob("*/case.json")):
        payload = json.loads(fixture_path.read_text(encoding="utf-8"))
        if payload.get("case", {}).get("case_id") == case_id:
            return payload
    raise FileNotFoundError(f"fixture not found: {case_id}")


def _student_steps(
    case_id: str,
    suffix: str,
    contents: list[str],
) -> list[Step]:
    return split_steps(
        "\n".join(contents),
        case_id,
        f"verify_sample_{case_id}_{suffix}",
    )


def build_samples() -> list[dict[str, object]]:
    samples: list[dict[str, object]] = []
    for case_id in TARGET_CASE_IDS:
        fixture = _fixture_by_case_id(case_id)
        reference_steps = [
            Step.model_validate(item) for item in fixture["reference_steps"]
        ]
        reference_contents = [step.content for step in reference_steps]

        samples.append(
            {
                "case_id": case_id,
                "construction": "参考链原文",
                "expected": "correct",
                "student_steps": _student_steps(
                    case_id,
                    "correct",
                    reference_contents,
                ),
                "reference_steps": reference_steps,
            }
        )
        samples.append(
            {
                "case_id": case_id,
                "construction": "预置学生链原样",
                "expected": "incorrect",
                "student_steps": split_steps(
                    fixture["student_raw_input"],
                    case_id,
                    f"verify_sample_{case_id}_incorrect",
                ),
                "reference_steps": reference_steps,
            }
        )
        if case_id in {"case_001", "case_005"}:
            incomplete_contents = reference_contents[:-1]
            construction = "参考链去掉最后一步"
        else:
            incomplete_contents = [
                *reference_contents[:1],
                *reference_contents[2:],
            ]
            construction = "参考链去除中间一步"
        samples.append(
            {
                "case_id": case_id,
                "construction": construction,
                "expected": "incomplete",
                "student_steps": _student_steps(
                    case_id,
                    "incomplete",
                    incomplete_contents,
                ),
                "reference_steps": reference_steps,
            }
        )
    return samples


def run_with_mode(
    samples: list[dict[str, object]],
    mode: str,
) -> list[str]:
    marker = f"verify_sample_{mode}"
    previous = os.environ.get("STEPWHERE_MODEL_MODE")
    os.environ["STEPWHERE_MODEL_MODE"] = mode
    try:
        outcomes = []
        for index, sample in enumerate(samples, start=1):
            outcome = verify_rewrite(
                sample["student_steps"],
                sample["reference_steps"],
                f"{marker}_{index}",
                sample["case_id"],
            )
            outcomes.append(outcome.result)
        return outcomes
    finally:
        if previous is None:
            os.environ.pop("STEPWHERE_MODEL_MODE", None)
        else:
            os.environ["STEPWHERE_MODEL_MODE"] = previous


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def render_markdown(
    samples: list[dict[str, object]],
    local_outcomes: list[str],
    local_reasons: list[str],
    model_outcomes: list[str] | None,
    model_note: str,
) -> str:
    local_matches = [
        expected == actual
        for expected, actual in zip(
            (sample["expected"] for sample in samples),
            local_outcomes,
        )
    ]
    model_matches = (
        [
            expected == actual
            for expected, actual in zip(
                (sample["expected"] for sample in samples),
                model_outcomes,
            )
        ]
        if model_outcomes is not None
        else []
    )
    lines = [
        "# R18 verify 小样本",
        "",
        f"> {NOTICE}",
        "",
        f"- 样本数：{len(samples)}",
        f"- local 期望=实际：{sum(local_matches)}/{len(samples)}",
        f"- model：{model_note}",
        f"- model 期望=实际：{f'{sum(model_matches)}/{len(samples)}' if model_outcomes is not None else '未跑'}",
        "",
        "| 编号 | case_id | 构造方式 | 期望 | local 实际 | local 一致? | local reason | model 实际 | model 一致? |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for index, sample in enumerate(samples):
        model_actual = (
            model_outcomes[index] if model_outcomes is not None else "未跑"
        )
        if model_outcomes is None:
            model_match = "—"
        else:
            model_match = "是" if model_matches[index] else "否"
        cells = [
            f"{index + 1:02d}",
            sample["case_id"],
            sample["construction"],
            sample["expected"],
            local_outcomes[index],
            "是" if local_matches[index] else "否",
            local_reasons[index],
            model_actual,
            model_match,
        ]
        lines.append("| " + " | ".join(_cell(item) for item in cells) + " |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    samples = build_samples()
    local_outcomes = run_with_mode(samples, "off")
    local_reasons = []
    # Reasons are collected without changing the construction/expected labels.
    previous = os.environ.get("STEPWHERE_MODEL_MODE")
    os.environ["STEPWHERE_MODEL_MODE"] = "off"
    try:
        for index, sample in enumerate(samples, start=1):
            outcome = verify_rewrite(
                sample["student_steps"],
                sample["reference_steps"],
                f"verify_reason_local_{index}",
                sample["case_id"],
            )
            local_reasons.append(outcome.reason)
    finally:
        if previous is None:
            os.environ.pop("STEPWHERE_MODEL_MODE", None)
        else:
            os.environ["STEPWHERE_MODEL_MODE"] = previous

    has_key = bool(os.environ.get("DEEPSEEK_API_KEY", "").strip())
    model_outcomes = (
        run_with_mode(samples, "on") if has_key else None
    )
    model_note = (
        "已用 MODEL_MODE=on 实跑"
        if model_outcomes is not None
        else "未跑（无 key）"
    )
    markdown = render_markdown(
        samples,
        local_outcomes,
        local_reasons,
        model_outcomes,
        model_note,
    )
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(markdown, encoding="utf-8")
    local_matches = sum(
        sample["expected"] == actual
        for sample, actual in zip(samples, local_outcomes)
    )
    print(
        json.dumps(
            {
                "samples": len(samples),
                "local_matches": local_matches,
                "model": model_note,
                "model_matches": (
                    sum(
                        sample["expected"] == actual
                        for sample, actual in zip(samples, model_outcomes)
                    )
                    if model_outcomes is not None
                    else None
                ),
                "output": str(OUTPUT_PATH),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
