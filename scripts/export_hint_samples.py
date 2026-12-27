"""Export local hint samples for the DS scoring round.

Only fixture inputs needed by the existing local engine are read:
``case``, ``reference_steps``, and ``student_raw_input``. ``gold`` is never
used as an engine input or exported. The script performs no network/database
operations and writes only ``docs/reviews/codex/r17-hint-samples.md``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from server.engine.align import align_steps  # noqa: E402
from server.engine.hint import build_hint  # noqa: E402
from server.engine.localize import localize_steps  # noqa: E402
from server.engine.split import split_steps  # noqa: E402
from server.schemas import Case, Step  # noqa: E402


OUTPUT_PATH = REPO_ROOT / "docs" / "reviews" / "codex" / "r17-hint-samples.md"
NOTICE = (
    "本地规则输出、非金标、供 DS 评分；"
    "不是评测结论，不以有 hint 代替 hint 质量通过"
)


def _escape_table(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def export_rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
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
            force_local=True,
        )
        _, first_error = localize_steps(
            align,
            student_steps,
            reference_steps,
            case.case_id,
            force_local=True,
        )
        if first_error is None:
            continue
        student_step = next(
            step
            for step in student_steps
            if step.step_id == first_error.step_id
        )
        hint = build_hint(first_error, student_step, force_local=True)
        rows.append(
            {
                "case_id": case.case_id,
                "k": first_error.k,
                "error_type": first_error.error_type,
                "hint_text": hint.hint_text,
            }
        )
    return rows


def render_markdown(rows: list[dict[str, object]]) -> str:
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


def main() -> int:
    rows = export_rows()
    OUTPUT_PATH.write_text(render_markdown(rows), encoding="utf-8")
    print(f"exported {len(rows)} local hint samples to {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
