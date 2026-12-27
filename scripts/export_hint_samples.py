"""Export local or model-path hint samples for the DS scoring round.

Only fixture inputs needed by the existing engine are read: ``case``,
``reference_steps``, and ``student_raw_input``. ``gold`` is never used as an
engine input or exported. The default local mode keeps the R17 output path and
format; model mode requires an enabled gateway and key, and never fabricates a
fallback file after a failed model call.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from server import gateway  # noqa: E402
from server.engine.align import align_steps  # noqa: E402
from server.engine.hint import build_hint  # noqa: E402
from server.engine.localize import localize_steps  # noqa: E402
from server.engine.split import split_steps  # noqa: E402
from server.schemas import Case, Step  # noqa: E402


LOCAL_OUTPUT_PATH = (
    REPO_ROOT / "docs" / "reviews" / "codex" / "r17-hint-samples.md"
)
MODEL_OUTPUT_PATH = (
    REPO_ROOT / "docs" / "reviews" / "codex" / "r18-hint-samples-model.md"
)
NOTICE = (
    "本地规则输出、非金标、供 DS 评分；"
    "不是评测结论，不以有 hint 代替 hint 质量通过"
)
MODEL_NOTICE = "模型口径原始输出、非金标、供 DS 评分前引用"


def _escape_table(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def export_rows(mode: str) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    force_local = mode == "local"
    cases_root = REPO_ROOT / "eval" / "cases"
    for fixture_path in sorted(cases_root.glob("*/case.json")):
        payload = json.loads(fixture_path.read_text(encoding="utf-8"))
        case = Case.model_validate(payload["case"])
        reference_steps = [
            Step.model_validate(item) for item in payload["reference_steps"]
        ]
        attempt_id = f"hint_export_{case.case_id}"
        student_steps = split_steps(
            payload["student_raw_input"],
            case.case_id,
            attempt_id,
        )
        align = align_steps(
            student_steps,
            reference_steps,
            attempt_id,
            case.case_id,
            force_local=force_local,
        )
        _, first_error = localize_steps(
            align,
            student_steps,
            reference_steps,
            case.case_id,
            force_local=force_local,
        )
        if first_error is None:
            continue
        student_step = next(
            step
            for step in student_steps
            if step.step_id == first_error.step_id
        )
        hint = build_hint(
            first_error,
            student_step,
            force_local=force_local,
        )
        rows.append(
            {
                "case_id": case.case_id,
                "k": first_error.k,
                "error_type": first_error.error_type,
                "hint_text": hint.hint_text,
            }
        )
    return rows


def render_local_markdown(rows: list[dict[str, object]]) -> str:
    lines = [
        "# R17 hint 样例",
        "",
        f"> {NOTICE}",
        "",
        f"导出数量：{len(rows)}",
        "",
        "| case_id | k | error_type | hint_text |",
        "|---|---:|---|---|",
    ]
    for row in rows:
        lines.append(
            "| "
            + " | ".join(
                _escape_table(row[key])
                for key in ("case_id", "k", "error_type", "hint_text")
            )
            + " |"
        )
    lines.append("")
    return "\n".join(lines)


def render_model_markdown(rows: list[dict[str, object]]) -> str:
    lines = [
        "# R18 hint 样例（model）",
        "",
        f"> {MODEL_NOTICE}",
        "",
        f"导出数量：{len(rows)}",
        "",
        "| case_id | k | error_type | hint_text | 口径(model) |",
        "|---|---:|---|---|---|",
    ]
    for row in rows:
        cells = [
            *(
                _escape_table(row[key])
                for key in ("case_id", "k", "error_type", "hint_text")
            ),
            "model",
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def _model_mode_available() -> bool:
    return gateway.model_enabled()


def _model_calls_failed() -> bool:
    snapshot = gateway.stats_snapshot()
    return any(
        bool(snapshot.get(prompt_name, {}).get("failures"))
        for prompt_name in ("align", "localize", "hint")
    )


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="导出 StepWhere hint 样例")
    parser.add_argument(
        "--mode",
        choices=("local", "model"),
        default="local",
        help="local 为默认；model 需要进程内模型开关与 key",
    )
    parser.add_argument(
        "--out",
        default="",
        help="输出路径；默认 local 保持 R17 文件，model 写 R18 模型文件",
    )
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    output_path = (
        Path(arguments.out).expanduser().resolve()
        if arguments.out
        else (
            LOCAL_OUTPUT_PATH
            if arguments.mode == "local"
            else MODEL_OUTPUT_PATH
        )
    )
    if arguments.mode == "model":
        if not _model_mode_available():
            print(
                "模型口径未执行：需要 STEPWHERE_MODEL_MODE 允许且 "
                "DEEPSEEK_API_KEY 非空。",
                file=sys.stderr,
            )
            return 2
        gateway.reset_stats()

    rows = export_rows(arguments.mode)
    if arguments.mode == "model" and _model_calls_failed():
        print(
            "模型口径未执行：至少一次模型调用失败并触发回退，未写入输出文件。",
            file=sys.stderr,
        )
        return 2

    output_path.parent.mkdir(parents=True, exist_ok=True)
    markdown = (
        render_local_markdown(rows)
        if arguments.mode == "local"
        else render_model_markdown(rows)
    )
    output_path.write_text(markdown, encoding="utf-8")
    print(
        f"exported {len(rows)} {arguments.mode} hint samples to {output_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
