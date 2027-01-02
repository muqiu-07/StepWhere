"""SQLite persistence for StepWhere.

The database is created lazily at ``STEPWHERE_DB_PATH`` (default:
``server/data/stepwhere.sqlite3``).  Runtime tables cover cases, steps,
attempts, aligns, first errors, hints, and P2 mistake patterns.
"""

from __future__ import annotations

import json
import logging
import os
import secrets
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from pydantic import ValidationError

from server.schemas import (
    Align,
    Attempt,
    Case,
    FirstError,
    Hint,
    MistakePattern,
    Step,
    now_iso,
)


LOGGER = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[1]
PRACTICE_CASE_IDS = {f"case_{number}" for number in range(901, 911)}
PRACTICE_TOPIC_VALUES = {"limit", "derivative", "integral", "series"}
PRACTICE_NOTICE = "离线演练示例：非评测夹具，练习记录仅存本机，不计入评测。"
_WAL_LOCK = threading.Lock()


class _Keeper:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.active = 0


_KEEPERS: dict[Path, _Keeper] = {}


def new_attempt_id() -> str:
    return f"attempt_{secrets.token_hex(6)}"


def new_step_id() -> str:
    return f"step_{secrets.token_hex(6)}"


def new_align_id() -> str:
    return f"align_{secrets.token_hex(4)}"


def new_first_error_id() -> str:
    return f"ferr_{secrets.token_hex(4)}"


def new_hint_id() -> str:
    return f"hint_{secrets.token_hex(4)}"


def new_learner_id() -> str:
    return f"anon_{secrets.token_hex(5)}"


def new_pattern_id() -> str:
    return f"mp_{secrets.token_hex(4)}"


def database_path() -> Path:
    configured = os.environ.get("STEPWHERE_DB_PATH", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(__file__).resolve().parent / "data" / "stepwhere.sqlite3"


def _retain_keeper(path: Path) -> None:
    with _WAL_LOCK:
        keeper = _KEEPERS.get(path)
        if keeper is None:
            connection = sqlite3.connect(path, check_same_thread=False)
            try:
                connection.execute("PRAGMA busy_timeout = 5000")
                journal_mode = connection.execute(
                    "PRAGMA journal_mode"
                ).fetchone()[0]
                if str(journal_mode).lower() != "wal":
                    connection.execute("PRAGMA journal_mode = WAL")
                # Materialize WAL/SHM and verify an immediate writer can start
                # before request connections begin their own transactions.
                connection.execute("BEGIN IMMEDIATE")
                connection.commit()
            except Exception:
                connection.close()
                raise
            keeper = _Keeper(connection)
            _KEEPERS[path] = keeper
        keeper.active += 1


def _release_keeper(path: Path) -> None:
    with _WAL_LOCK:
        keeper = _KEEPERS.get(path)
        if keeper is None:
            return
        keeper.active -= 1
        if keeper.active == 0:
            del _KEEPERS[path]
            try:
                keeper.connection.close()
            except sqlite3.Error:
                pass


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    _retain_keeper(path)
    connection: sqlite3.Connection | None = None
    try:
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 5000")
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
    finally:
        try:
            if connection is not None:
                connection.close()
        finally:
            _release_keeper(path)


def init_db() -> None:
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                subject TEXT NOT NULL,
                stem TEXT NOT NULL,
                case_type TEXT NOT NULL,
                variant_of_case_id TEXT,
                reference_step_ids TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                tags TEXT NOT NULL,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL,
                active INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS steps (
                step_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                attempt_id TEXT,
                owner_type TEXT NOT NULL,
                seq INTEGER NOT NULL,
                content TEXT NOT NULL,
                latex TEXT,
                source TEXT NOT NULL,
                ocr_confidence REAL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_steps_case_owner
                ON steps(case_id, owner_type, status, seq);
            CREATE INDEX IF NOT EXISTS idx_steps_attempt
                ON steps(attempt_id, owner_type, status, seq);

            CREATE TABLE IF NOT EXISTS attempts (
                attempt_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                learner_id TEXT NOT NULL,
                attempt_no INTEGER NOT NULL,
                parent_attempt_id TEXT,
                status TEXT NOT NULL,
                step_ids TEXT NOT NULL,
                raw_input TEXT,
                image_ref TEXT,
                started_at TEXT NOT NULL,
                submitted_at TEXT,
                result TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_attempts_learner_case
                ON attempts(learner_id, case_id, attempt_no);

            CREATE TABLE IF NOT EXISTS aligns (
                align_id TEXT PRIMARY KEY,
                attempt_id TEXT NOT NULL,
                case_id TEXT NOT NULL,
                mappings TEXT NOT NULL,
                unmatched_student_step_ids TEXT NOT NULL,
                unmatched_reference_step_ids TEXT NOT NULL,
                strategy TEXT NOT NULL,
                confidence REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_aligns_attempt
                ON aligns(attempt_id);

            CREATE TABLE IF NOT EXISTS first_errors (
                first_error_id TEXT PRIMARY KEY,
                attempt_id TEXT NOT NULL UNIQUE,
                case_id TEXT NOT NULL,
                k INTEGER NOT NULL,
                step_id TEXT NOT NULL,
                error_type TEXT NOT NULL,
                evidence TEXT NOT NULL,
                confidence REAL NOT NULL,
                fallback TEXT NOT NULL,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS hints (
                hint_id TEXT PRIMARY KEY,
                attempt_id TEXT NOT NULL,
                case_id TEXT NOT NULL,
                first_error_id TEXT NOT NULL UNIQUE,
                k INTEGER NOT NULL,
                target_step_id TEXT NOT NULL,
                hint_text TEXT NOT NULL,
                scope TEXT NOT NULL,
                source TEXT NOT NULL,
                model TEXT,
                prompt_version TEXT,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_hints_attempt
                ON hints(attempt_id);

            CREATE TABLE IF NOT EXISTS mistake_patterns (
                pattern_id TEXT PRIMARY KEY,
                learner_id TEXT NOT NULL,
                error_type TEXT NOT NULL,
                concept_tag TEXT NOT NULL,
                occurrence_count INTEGER NOT NULL,
                case_ids TEXT NOT NULL,
                variant_case_id TEXT,
                variant_status TEXT NOT NULL,
                variant_attempt_id TEXT,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                UNIQUE (learner_id, error_type, concept_tag)
            );
            CREATE INDEX IF NOT EXISTS idx_mistake_patterns_learner
                ON mistake_patterns(learner_id, last_seen_at);
            """
        )


def _practice_record_from_item(
    item: object, created_at: str
) -> tuple[Case, list[Step]]:
    expected_keys = {
        "case_id",
        "topic",
        "title",
        "stem",
        "sample_input",
        "reference_steps",
    }
    if not isinstance(item, dict):
        raise ValueError("practice case must be an object")
    if set(item) != expected_keys:
        raise ValueError("practice case keys must match the CR-0007 contract")

    case_id = item["case_id"]
    if not isinstance(case_id, str) or case_id not in PRACTICE_CASE_IDS:
        raise ValueError("case_id must be case_901 through case_910")
    topic = item["topic"]
    if not isinstance(topic, str) or topic not in PRACTICE_TOPIC_VALUES:
        raise ValueError("topic must be limit, derivative, integral, or series")
    for field in ("title", "stem", "sample_input"):
        if not isinstance(item[field], str) or not item[field].strip():
            raise ValueError(f"{field} must be a non-empty string")

    raw_steps = item["reference_steps"]
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError("reference_steps must be a non-empty list")
    if any(not isinstance(step, str) or not step.strip() for step in raw_steps):
        raise ValueError("reference_steps items must be non-empty strings")

    number = int(case_id.removeprefix("case_"))
    step_ids = [
        f"step_ref_{number}_{seq}" for seq in range(1, len(raw_steps) + 1)
    ]
    case = Case(
        case_id=case_id,
        title=item["title"],
        subject="calculus",
        stem=item["stem"],
        case_type="main",
        variant_of_case_id=None,
        reference_step_ids=step_ids,
        difficulty="medium",
        tags=["practice", topic],
        source="seed",
        created_at=created_at,
        active=True,
    )
    steps = [
        Step(
            step_id=step_ids[index - 1],
            case_id=case_id,
            attempt_id=None,
            owner_type="reference",
            seq=index,
            content=content,
            latex=None,
            source="reference",
            ocr_confidence=None,
            status="active",
            created_at=created_at,
        )
        for index, content in enumerate(raw_steps, start=1)
    ]
    return case, steps


def seed_practice_cases(file_path: str | Path | None = None) -> int:
    """Seed practice cases only when ``STEPWHERE_PRACTICE_FILE`` is explicit.

    The file is validated against the CR-0007 shape before any database write.
    Invalid top-level files and invalid individual cases are logged and skipped.
    Existing ``case_901``–``case_910`` rows are never updated or overwritten.
    """

    configured = (
        str(file_path)
        if file_path is not None
        else os.environ.get("STEPWHERE_PRACTICE_FILE", "").strip()
    )
    if not configured:
        return 0

    practice_path = Path(configured).expanduser()
    if not practice_path.is_file():
        LOGGER.warning("Practice file is missing: %s", practice_path)
        return 0
    try:
        payload = json.loads(practice_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        LOGGER.warning("Skipping invalid practice file %s: %s", practice_path, exc)
        return 0

    if (
        not isinstance(payload, dict)
        or set(payload) != {"notice", "cases"}
        or payload["notice"] != PRACTICE_NOTICE
        or not isinstance(payload["cases"], list)
    ):
        LOGGER.warning("Skipping invalid practice file shape: %s", practice_path)
        return 0

    created_at = now_iso()
    prepared: list[tuple[Case, list[Step]]] = []
    seen_ids: set[str] = set()
    for item in payload["cases"]:
        case_id = item.get("case_id") if isinstance(item, dict) else None
        try:
            case, steps = _practice_record_from_item(item, created_at)
            if case.case_id in seen_ids:
                raise ValueError("duplicate practice case_id")
        except (ValidationError, ValueError, TypeError) as exc:
            LOGGER.warning(
                "Skipping invalid practice case %s: %s", case_id or "<unknown>", exc
            )
            continue
        seen_ids.add(case.case_id)
        prepared.append((case, steps))

    loaded = 0
    with _connect() as connection:
        for case, steps in prepared:
            existing = connection.execute(
                "SELECT 1 FROM cases WHERE case_id = ?", (case.case_id,)
            ).fetchone()
            if existing is not None:
                continue
            connection.execute(
                """
                INSERT INTO cases (
                    case_id, title, subject, stem, case_type, variant_of_case_id,
                    reference_step_ids, difficulty, tags, source, created_at, active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case.case_id,
                    case.title,
                    case.subject,
                    case.stem,
                    case.case_type,
                    case.variant_of_case_id,
                    json.dumps(case.reference_step_ids, ensure_ascii=False),
                    case.difficulty,
                    json.dumps(case.tags, ensure_ascii=False),
                    case.source,
                    case.created_at,
                    int(case.active),
                ),
            )
            for step in steps:
                _insert_step(connection, step)
            loaded += 1
    return loaded


def seed_cases() -> int:
    """Load ``case`` and ``reference_steps`` only from each fixture into SQLite.

    ``student_raw_input`` and ``gold`` are never accessed here. Missing,
    incomplete, or invalid fixtures are skipped so the service can still start.
    """

    cases_root = REPO_ROOT / "eval" / "cases"
    if not cases_root.is_dir():
        return 0

    loaded = 0
    for fixture_path in sorted(cases_root.glob("*/case.json")):
        try:
            payload = json.loads(fixture_path.read_text(encoding="utf-8"))
            case = Case.model_validate(payload.get("case"))
            reference_steps = [
                Step.model_validate(item)
                for item in (payload.get("reference_steps") or [])
            ]
            if not reference_steps:
                raise ValueError("reference_steps is empty")
            reference_ids = [item.step_id for item in reference_steps]
            if case.reference_step_ids != reference_ids:
                raise ValueError("reference_step_ids do not match reference_steps")
            if any(
                item.owner_type != "reference"
                or item.case_id != case.case_id
                or item.status != "active"
                for item in reference_steps
            ):
                raise ValueError("invalid reference step ownership or status")
        except (OSError, json.JSONDecodeError, ValidationError, ValueError) as exc:
            LOGGER.warning("Skipping invalid case fixture %s: %s", fixture_path, exc)
            continue

        with _connect() as connection:
            connection.execute(
                """
                INSERT INTO cases (
                    case_id, title, subject, stem, case_type, variant_of_case_id,
                    reference_step_ids, difficulty, tags, source, created_at, active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(case_id) DO UPDATE SET
                    title=excluded.title,
                    subject=excluded.subject,
                    stem=excluded.stem,
                    case_type=excluded.case_type,
                    variant_of_case_id=excluded.variant_of_case_id,
                    reference_step_ids=excluded.reference_step_ids,
                    difficulty=excluded.difficulty,
                    tags=excluded.tags,
                    source=excluded.source,
                    created_at=excluded.created_at,
                    active=excluded.active
                """,
                (
                    case.case_id,
                    case.title,
                    case.subject,
                    case.stem,
                    case.case_type,
                    case.variant_of_case_id,
                    json.dumps(case.reference_step_ids, ensure_ascii=False),
                    case.difficulty,
                    json.dumps(case.tags, ensure_ascii=False),
                    case.source,
                    case.created_at,
                    int(case.active),
                ),
            )
            for step in reference_steps:
                connection.execute(
                    """
                    INSERT INTO steps (
                        step_id, case_id, attempt_id, owner_type, seq, content,
                        latex, source, ocr_confidence, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(step_id) DO UPDATE SET
                        case_id=excluded.case_id,
                        attempt_id=excluded.attempt_id,
                        owner_type=excluded.owner_type,
                        seq=excluded.seq,
                        content=excluded.content,
                        latex=excluded.latex,
                        source=excluded.source,
                        ocr_confidence=excluded.ocr_confidence,
                        status=excluded.status,
                        created_at=excluded.created_at
                    """,
                    (
                        step.step_id,
                        step.case_id,
                        step.attempt_id,
                        step.owner_type,
                        step.seq,
                        step.content,
                        step.latex,
                        step.source,
                        step.ocr_confidence,
                        step.status,
                        step.created_at,
                    ),
                )
        loaded += 1
    return loaded


def list_case_summaries() -> list[dict[str, object]]:
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT case_id, title, subject, difficulty, stem, tags
            FROM cases
            ORDER BY case_id
            """
        ).fetchall()
    return [
        {
            "case_id": row["case_id"],
            "title": row["title"],
            "subject": row["subject"],
            "difficulty": row["difficulty"],
            "stem": row["stem"],
            "tags": json.loads(row["tags"]),
        }
        for row in rows
    ]


def _case_from_row(row: sqlite3.Row) -> Case:
    return Case.model_validate(
        {
            "case_id": row["case_id"],
            "title": row["title"],
            "subject": row["subject"],
            "stem": row["stem"],
            "case_type": row["case_type"],
            "variant_of_case_id": row["variant_of_case_id"],
            "reference_step_ids": json.loads(row["reference_step_ids"]),
            "difficulty": row["difficulty"],
            "tags": json.loads(row["tags"]),
            "source": row["source"],
            "created_at": row["created_at"],
            "active": bool(row["active"]),
        }
    )


def _step_from_row(row: sqlite3.Row) -> Step:
    return Step.model_validate(dict(row))


def get_case(case_id: str) -> tuple[Case, list[Step]] | None:
    with _connect() as connection:
        case_row = connection.execute(
            "SELECT * FROM cases WHERE case_id = ?", (case_id,)
        ).fetchone()
        if case_row is None:
            return None
        step_rows = connection.execute(
            """
            SELECT * FROM steps
            WHERE case_id = ? AND owner_type = 'reference' AND status = 'active'
            ORDER BY seq
            """,
            (case_id,),
        ).fetchall()
    return _case_from_row(case_row), [_step_from_row(row) for row in step_rows]


def create_custom_case(
    stem: str,
    reference_steps: list[str],
    *,
    title: str | None = None,
    subject: str = "other",
    difficulty: str = "medium",
    tags: list[str] | None = None,
) -> tuple[Case, list[Step]]:
    """Create a user-supplied case and its reference steps atomically.

    Custom case IDs start at ``case_1001`` and use the smallest unused number.
    The ID selection and both inserts run under one ``BEGIN IMMEDIATE``
    transaction so concurrent requests cannot reuse an ID.
    """

    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        rows = connection.execute(
            "SELECT case_id FROM cases WHERE case_id LIKE 'case_%'"
        ).fetchall()
        existing_ids = {row["case_id"] for row in rows}
        number = 1001
        while f"case_{number}" in existing_ids:
            number += 1

        case_id = f"case_{number}"
        created_at = now_iso()
        cleaned_tags = list(tags or [])

        reference_step_ids = [
            f"step_ref_{number}_{seq}"
            for seq in range(1, len(reference_steps) + 1)
        ]
        case = Case(
            case_id=case_id,
            title=title if title is not None else "自建题",
            subject=subject,
            stem=stem,
            case_type="main",
            variant_of_case_id=None,
            reference_step_ids=reference_step_ids,
            difficulty=difficulty,
            tags=cleaned_tags,
            source="user_input",
            created_at=created_at,
            active=True,
        )
        steps = [
            Step(
                step_id=reference_step_ids[index - 1],
                case_id=case_id,
                attempt_id=None,
                owner_type="reference",
                seq=index,
                content=content,
                latex=None,
                source="reference",
                ocr_confidence=None,
                status="active",
                created_at=created_at,
            )
            for index, content in enumerate(reference_steps, start=1)
        ]

        connection.execute(
            """
            INSERT INTO cases (
                case_id, title, subject, stem, case_type, variant_of_case_id,
                reference_step_ids, difficulty, tags, source, created_at, active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case.case_id,
                case.title,
                case.subject,
                case.stem,
                case.case_type,
                case.variant_of_case_id,
                json.dumps(case.reference_step_ids, ensure_ascii=False),
                case.difficulty,
                json.dumps(case.tags, ensure_ascii=False),
                case.source,
                case.created_at,
                int(case.active),
            ),
        )
        for step in steps:
            _insert_step(connection, step)
    return case, steps


def get_reference_steps(case_id: str) -> list[Step]:
    result = get_case(case_id)
    return [] if result is None else result[1]


def next_attempt_no(learner_id: str, case_id: str) -> int:
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT COALESCE(MAX(attempt_no), 0) AS max_no
            FROM attempts WHERE learner_id = ? AND case_id = ?
            """,
            (learner_id, case_id),
        ).fetchone()
    return int(row["max_no"]) + 1


def _attempt_values(attempt: Attempt) -> tuple[object, ...]:
    return (
        attempt.attempt_id,
        attempt.case_id,
        attempt.learner_id,
        attempt.attempt_no,
        attempt.parent_attempt_id,
        attempt.status,
        json.dumps(attempt.step_ids, ensure_ascii=False),
        attempt.raw_input,
        attempt.image_ref,
        attempt.started_at,
        attempt.submitted_at,
        attempt.result,
    )


def _insert_attempt(connection: sqlite3.Connection, attempt: Attempt) -> None:
    connection.execute(
        """
        INSERT INTO attempts (
            attempt_id, case_id, learner_id, attempt_no, parent_attempt_id,
            status, step_ids, raw_input, image_ref, started_at, submitted_at,
            result
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        _attempt_values(attempt),
    )


def _insert_step(connection: sqlite3.Connection, step: Step) -> None:
    connection.execute(
        """
        INSERT INTO steps (
            step_id, case_id, attempt_id, owner_type, seq, content, latex,
            source, ocr_confidence, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            step.step_id,
            step.case_id,
            step.attempt_id,
            step.owner_type,
            step.seq,
            step.content,
            step.latex,
            step.source,
            step.ocr_confidence,
            step.status,
            step.created_at,
        ),
    )


def save_attempt_with_steps(attempt: Attempt, steps: list[Step]) -> None:
    with _connect() as connection:
        _insert_attempt(connection, attempt)
        for step in steps:
            _insert_step(connection, step)


def replace_attempt_steps(attempt: Attempt, steps: list[Step]) -> None:
    with _connect() as connection:
        connection.execute(
            """
            UPDATE steps SET status = 'deleted'
            WHERE attempt_id = ? AND owner_type = 'student' AND status = 'active'
            """,
            (attempt.attempt_id,),
        )
        for step in steps:
            _insert_step(connection, step)
        connection.execute(
            "UPDATE attempts SET status = ?, step_ids = ? WHERE attempt_id = ?",
            (
                attempt.status,
                json.dumps(attempt.step_ids, ensure_ascii=False),
                attempt.attempt_id,
            ),
        )


def update_attempt_state(
    attempt_id: str, status: str, result: str | None = None
) -> None:
    with _connect() as connection:
        if result is None:
            connection.execute(
                "UPDATE attempts SET status = ? WHERE attempt_id = ?",
                (status, attempt_id),
            )
        else:
            connection.execute(
                "UPDATE attempts SET status = ?, result = ? WHERE attempt_id = ?",
                (status, result, attempt_id),
            )


def get_attempt(attempt_id: str) -> Attempt | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT * FROM attempts WHERE attempt_id = ?", (attempt_id,)
        ).fetchone()
    if row is None:
        return None
    return Attempt.model_validate(
        {
            "attempt_id": row["attempt_id"],
            "case_id": row["case_id"],
            "learner_id": row["learner_id"],
            "attempt_no": row["attempt_no"],
            "parent_attempt_id": row["parent_attempt_id"],
            "status": row["status"],
            "step_ids": json.loads(row["step_ids"]),
            "raw_input": row["raw_input"],
            "image_ref": row["image_ref"],
            "started_at": row["started_at"],
            "submitted_at": row["submitted_at"],
            "result": row["result"],
        }
    )


def get_active_steps(attempt_id: str) -> list[Step]:
    with _connect() as connection:
        attempt_row = connection.execute(
            "SELECT step_ids FROM attempts WHERE attempt_id = ?", (attempt_id,)
        ).fetchone()
        if attempt_row is None:
            return []
        ordered_ids = json.loads(attempt_row["step_ids"])
        if not ordered_ids:
            return []
        placeholders = ",".join("?" for _ in ordered_ids)
        rows = connection.execute(
            f"""
            SELECT * FROM steps
            WHERE attempt_id = ? AND owner_type = 'student'
              AND status = 'active' AND step_id IN ({placeholders})
            """,
            (attempt_id, *ordered_ids),
        ).fetchall()
    by_id = {row["step_id"]: _step_from_row(row) for row in rows}
    return [by_id[step_id] for step_id in ordered_ids if step_id in by_id]


def save_align(align: Align) -> None:
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO aligns (
                align_id, attempt_id, case_id, mappings,
                unmatched_student_step_ids, unmatched_reference_step_ids,
                strategy, confidence, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                align.align_id,
                align.attempt_id,
                align.case_id,
                json.dumps(
                    [item.model_dump(mode="json") for item in align.mappings],
                    ensure_ascii=False,
                ),
                json.dumps(align.unmatched_student_step_ids, ensure_ascii=False),
                json.dumps(align.unmatched_reference_step_ids, ensure_ascii=False),
                align.strategy,
                align.confidence,
                align.status,
                align.created_at,
            ),
        )


def get_latest_align(attempt_id: str) -> Align | None:
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT * FROM aligns WHERE attempt_id = ?
            ORDER BY rowid DESC LIMIT 1
            """,
            (attempt_id,),
        ).fetchone()
    if row is None:
        return None
    return Align.model_validate(
        {
            "align_id": row["align_id"],
            "attempt_id": row["attempt_id"],
            "case_id": row["case_id"],
            "mappings": json.loads(row["mappings"]),
            "unmatched_student_step_ids": json.loads(
                row["unmatched_student_step_ids"]
            ),
            "unmatched_reference_step_ids": json.loads(
                row["unmatched_reference_step_ids"]
            ),
            "strategy": row["strategy"],
            "confidence": row["confidence"],
            "status": row["status"],
            "created_at": row["created_at"],
        }
    )


def replace_diagnosis_records(
    attempt_id: str,
    first_error: FirstError | None,
    hint: Hint | None,
) -> None:
    with _connect() as connection:
        connection.execute("DELETE FROM hints WHERE attempt_id = ?", (attempt_id,))
        connection.execute(
            "DELETE FROM first_errors WHERE attempt_id = ?", (attempt_id,)
        )
        if first_error is not None:
            connection.execute(
                """
                INSERT INTO first_errors (
                    first_error_id, attempt_id, case_id, k, step_id, error_type,
                    evidence, confidence, fallback, source, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    first_error.first_error_id,
                    first_error.attempt_id,
                    first_error.case_id,
                    first_error.k,
                    first_error.step_id,
                    first_error.error_type,
                    first_error.evidence,
                    first_error.confidence,
                    first_error.fallback,
                    first_error.source,
                    first_error.created_at,
                ),
            )
        if hint is not None:
            connection.execute(
                """
                INSERT INTO hints (
                    hint_id, attempt_id, case_id, first_error_id, k,
                    target_step_id, hint_text, scope, source, model,
                    prompt_version, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hint.hint_id,
                    hint.attempt_id,
                    hint.case_id,
                    hint.first_error_id,
                    hint.k,
                    hint.target_step_id,
                    hint.hint_text,
                    hint.scope,
                    hint.source,
                    hint.model,
                    hint.prompt_version,
                    hint.created_at,
                ),
            )


def get_latest_first_error(attempt_id: str) -> FirstError | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT * FROM first_errors WHERE attempt_id = ?", (attempt_id,)
        ).fetchone()
    if row is None:
        return None
    return FirstError.model_validate(dict(row))


def get_latest_hint(attempt_id: str) -> Hint | None:
    with _connect() as connection:
        row = connection.execute(
            """
            SELECT * FROM hints WHERE attempt_id = ?
            ORDER BY rowid DESC LIMIT 1
            """,
            (attempt_id,),
        ).fetchone()
    if row is None:
        return None
    return Hint.model_validate(dict(row))


def _mistake_pattern_from_row(row: sqlite3.Row) -> MistakePattern:
    return MistakePattern.model_validate(
        {
            "pattern_id": row["pattern_id"],
            "learner_id": row["learner_id"],
            "error_type": row["error_type"],
            "concept_tag": row["concept_tag"],
            "occurrence_count": row["occurrence_count"],
            "case_ids": json.loads(row["case_ids"]),
            "variant_case_id": row["variant_case_id"],
            "variant_status": row["variant_status"],
            "variant_attempt_id": row["variant_attempt_id"],
            "first_seen_at": row["first_seen_at"],
            "last_seen_at": row["last_seen_at"],
        }
    )


def record_mistake_pattern(
    learner_id: str, first_error: FirstError
) -> MistakePattern | None:
    """Aggregate one non-empty FirstError into the learner's mistake pattern."""

    with _connect() as connection:
        case_row = connection.execute(
            "SELECT tags FROM cases WHERE case_id = ?", (first_error.case_id,)
        ).fetchone()
        if case_row is None:
            return None
        tags = json.loads(case_row["tags"])
        concept_tag = next(
            (
                str(tag).strip()[:40]
                for tag in tags
                if isinstance(tag, str) and str(tag).strip()
            ),
            "未分类",
        )
        existing = connection.execute(
            """
            SELECT * FROM mistake_patterns
            WHERE learner_id = ? AND error_type = ? AND concept_tag = ?
            """,
            (learner_id, first_error.error_type, concept_tag),
        ).fetchone()
        timestamp = first_error.created_at
        if existing is None:
            case_ids = [first_error.case_id]
            connection.execute(
                """
                INSERT INTO mistake_patterns (
                    pattern_id, learner_id, error_type, concept_tag,
                    occurrence_count, case_ids, variant_case_id,
                    variant_status, variant_attempt_id, first_seen_at,
                    last_seen_at
                ) VALUES (?, ?, ?, ?, 1, ?, NULL, 'not_assigned', NULL, ?, ?)
                """,
                (
                    new_pattern_id(),
                    learner_id,
                    first_error.error_type,
                    concept_tag,
                    json.dumps(case_ids, ensure_ascii=False),
                    timestamp,
                    timestamp,
                ),
            )
            pattern_id = connection.execute(
                """
                SELECT pattern_id FROM mistake_patterns
                WHERE learner_id = ? AND error_type = ? AND concept_tag = ?
                """,
                (learner_id, first_error.error_type, concept_tag),
            ).fetchone()["pattern_id"]
        else:
            case_ids = json.loads(existing["case_ids"])
            if first_error.case_id not in case_ids:
                case_ids.append(first_error.case_id)
            last_seen_at = max(existing["last_seen_at"], timestamp)
            connection.execute(
                """
                UPDATE mistake_patterns
                SET occurrence_count = occurrence_count + 1,
                    case_ids = ?, last_seen_at = ?
                WHERE pattern_id = ?
                """,
                (
                    json.dumps(case_ids, ensure_ascii=False),
                    last_seen_at,
                    existing["pattern_id"],
                ),
            )
            pattern_id = existing["pattern_id"]
        row = connection.execute(
            "SELECT * FROM mistake_patterns WHERE pattern_id = ?", (pattern_id,)
        ).fetchone()
    return _mistake_pattern_from_row(row)


def list_mistake_patterns(learner_id: str) -> list[MistakePattern]:
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT * FROM mistake_patterns
            WHERE learner_id = ?
            ORDER BY last_seen_at DESC, pattern_id
            """,
            (learner_id,),
        ).fetchall()
    return [_mistake_pattern_from_row(row) for row in rows]


def list_mistake_patterns_for_case(
    learner_id: str, case_id: str
) -> list[MistakePattern]:
    return [
        pattern
        for pattern in list_mistake_patterns(learner_id)
        if case_id in pattern.case_ids
    ]


def list_active_variant_cases() -> list[Case]:
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT * FROM cases
            WHERE case_type = 'variant' AND active = 1
            ORDER BY case_id
            """
        ).fetchall()
    return [_case_from_row(row) for row in rows]


def assign_variant(
    pattern_id: str, variant_case_id: str
) -> MistakePattern | None:
    """Assign a real variant without overwriting an existing assignment/result."""

    with _connect() as connection:
        existing = connection.execute(
            "SELECT * FROM mistake_patterns WHERE pattern_id = ?", (pattern_id,)
        ).fetchone()
        if existing is None:
            return None
        if existing["variant_case_id"] is not None:
            return _mistake_pattern_from_row(existing)
        connection.execute(
            """
            UPDATE mistake_patterns
            SET variant_case_id = ?, variant_status = 'assigned',
                variant_attempt_id = NULL
            WHERE pattern_id = ?
            """,
            (variant_case_id, pattern_id),
        )
        row = connection.execute(
            "SELECT * FROM mistake_patterns WHERE pattern_id = ?", (pattern_id,)
        ).fetchone()
    return _mistake_pattern_from_row(row)


def claim_variant_attempt(
    learner_id: str, variant_case_id: str, attempt_id: str
) -> int:
    """Bind a newly created variant attempt to matching assigned patterns."""

    with _connect() as connection:
        cursor = connection.execute(
            """
            UPDATE mistake_patterns
            SET variant_attempt_id = ?
            WHERE learner_id = ? AND variant_case_id = ?
              AND variant_status = 'assigned' AND variant_attempt_id IS NULL
            """,
            (attempt_id, learner_id, variant_case_id),
        )
    return cursor.rowcount


def update_variant_result(
    learner_id: str,
    variant_case_id: str,
    variant_attempt_id: str,
    result: str,
) -> int:
    """Resolve assigned patterns from the variant chain's verify result."""

    variant_status = "passed" if result == "correct" else "failed"
    with _connect() as connection:
        cursor = connection.execute(
            """
            UPDATE mistake_patterns
            SET variant_status = ?
            WHERE learner_id = ? AND variant_case_id = ?
              AND variant_attempt_id = ?
              AND variant_status IN ('assigned', 'failed')
            """,
            (variant_status, learner_id, variant_case_id, variant_attempt_id),
        )
    return cursor.rowcount
