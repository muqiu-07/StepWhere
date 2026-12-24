"""Pydantic v2 models for the StepWhere business contract.

The seven runtime objects mirror ``docs/contracts/data_model.md`` v1.0.
Request helpers are intentionally separate from those persisted objects.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def now_iso() -> str:
    """Return the current ISO 8601 time with the contract's +08:00 offset."""

    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


Tag = Annotated[str, Field(min_length=1, max_length=40)]
Confidence = Annotated[float, Field(ge=0.0, le=1.0)]


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Case(ContractModel):
    case_id: str = Field(pattern=r"^case_[0-9]{3,}$")
    title: str = Field(min_length=1, max_length=120)
    subject: Literal["calculus", "linear_algebra", "probability", "other"]
    stem: str = Field(min_length=1, max_length=4000)
    case_type: Literal["main", "variant"]
    variant_of_case_id: str | None = None
    reference_step_ids: list[str] = Field(min_length=1)
    difficulty: Literal["easy", "medium", "hard"]
    tags: list[Tag] = Field(default_factory=list)
    source: Literal["seed", "textbook", "user_input", "generated"]
    created_at: str
    active: bool

    @field_validator("tags")
    @classmethod
    def tags_must_be_unique(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("tags must be unique")
        return value

    @model_validator(mode="after")
    def variant_requires_parent(self) -> "Case":
        if self.case_type == "variant" and not self.variant_of_case_id:
            raise ValueError("variant cases require variant_of_case_id")
        return self


class Step(ContractModel):
    step_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    attempt_id: str | None = None
    owner_type: Literal["reference", "student"]
    seq: int = Field(ge=1)
    content: str = Field(min_length=1, max_length=2000)
    latex: str | None = None
    source: Literal["reference", "ocr", "manual", "split"]
    ocr_confidence: Confidence | None = None
    status: Literal["active", "deleted"]
    created_at: str

    @model_validator(mode="after")
    def ownership_matches(self) -> "Step":
        if self.owner_type == "student" and self.attempt_id is None:
            raise ValueError("student steps require attempt_id")
        if self.owner_type == "reference" and self.attempt_id is not None:
            raise ValueError("reference steps must have attempt_id=null")
        if self.source == "ocr" and self.ocr_confidence is None:
            raise ValueError("ocr steps require ocr_confidence")
        return self


class AlignMapping(ContractModel):
    student_step_id: str = Field(min_length=1)
    reference_step_ids: list[str] = Field(min_length=1)
    relation: Literal["match", "partial"]
    confidence: Confidence


class Align(ContractModel):
    align_id: str = Field(min_length=1)
    attempt_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    mappings: list[AlignMapping]
    unmatched_student_step_ids: list[str]
    unmatched_reference_step_ids: list[str]
    strategy: Literal["exact", "latex", "semantic", "manual"]
    confidence: Confidence
    status: Literal["draft", "confirmed", "failed"]
    created_at: str

    @model_validator(mode="after")
    def mappings_are_consistent(self) -> "Align":
        mapped_students = [item.student_step_id for item in self.mappings]
        if len(mapped_students) != len(set(mapped_students)):
            raise ValueError("student steps may appear at most once in mappings")
        if set(mapped_students) & set(self.unmatched_student_step_ids):
            raise ValueError("student steps cannot be both mapped and unmatched")
        if len(self.unmatched_student_step_ids) != len(set(self.unmatched_student_step_ids)):
            raise ValueError("unmatched_student_step_ids must be unique")
        mapped_references = [
            step_id for item in self.mappings for step_id in item.reference_step_ids
        ]
        if set(mapped_references) & set(self.unmatched_reference_step_ids):
            raise ValueError("reference steps cannot be both mapped and unmatched")
        if len(self.unmatched_reference_step_ids) != len(
            set(self.unmatched_reference_step_ids)
        ):
            raise ValueError("unmatched_reference_step_ids must be unique")
        return self


class FirstError(ContractModel):
    first_error_id: str = Field(min_length=1)
    attempt_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    k: int = Field(ge=1)
    step_id: str = Field(min_length=1)
    error_type: Literal["概念", "计算", "审题", "方法"]
    evidence: str = Field(min_length=1, max_length=500)
    confidence: Confidence
    fallback: Literal["none", "ask_user_select_step", "manual_review", "demo_mode"]
    source: Literal["auto", "user_selected", "fallback_demo"]
    created_at: str


class Hint(ContractModel):
    hint_id: str = Field(min_length=1)
    attempt_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    first_error_id: str = Field(min_length=1)
    k: int = Field(ge=1)
    target_step_id: str = Field(min_length=1)
    hint_text: str = Field(min_length=1, max_length=300)
    scope: Literal["step_only"]
    source: Literal["template", "model", "demo"]
    model: str | None = None
    prompt_version: str | None = None
    created_at: str


class Attempt(ContractModel):
    attempt_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    learner_id: str = Field(pattern=r"^anon_[a-z0-9]+$")
    attempt_no: int = Field(ge=1)
    parent_attempt_id: str | None = None
    status: Literal[
        "capturing",
        "submitted",
        "reviewed",
        "diagnosed",
        "hinted",
        "verified",
        "abandoned",
    ]
    step_ids: list[str]
    raw_input: str | None = Field(default=None, min_length=1, max_length=8000)
    image_ref: str | None = None
    started_at: str
    submitted_at: str | None = None
    result: Literal["pending", "correct", "incorrect", "incomplete"]

    @model_validator(mode="after")
    def state_invariants(self) -> "Attempt":
        if self.status != "capturing" and not self.step_ids:
            raise ValueError("submitted or later attempts require step_ids")
        if self.status != "capturing" and self.submitted_at is None:
            raise ValueError("submitted or later attempts require submitted_at")
        if (
            self.parent_attempt_id is None
            and self.status != "capturing"
            and self.raw_input is None
            and self.image_ref is None
        ):
            raise ValueError("root attempts require raw_input or image_ref")
        return self


class MistakePattern(ContractModel):
    pattern_id: str = Field(min_length=1)
    learner_id: str = Field(pattern=r"^anon_[a-z0-9]+$")
    error_type: Literal["概念", "计算", "审题", "方法"]
    concept_tag: Tag
    occurrence_count: int = Field(ge=1)
    case_ids: list[str] = Field(min_length=1)
    variant_case_id: str | None = None
    variant_status: Literal["not_assigned", "assigned", "passed", "failed"]
    variant_attempt_id: str | None = None
    first_seen_at: str
    last_seen_at: str

    @model_validator(mode="after")
    def variant_fields_match_status(self) -> "MistakePattern":
        if self.variant_status == "not_assigned":
            if self.variant_case_id is not None or self.variant_attempt_id is not None:
                raise ValueError("not_assigned variant must not reference cases or attempts")
        elif self.variant_case_id is None:
            raise ValueError("assigned or completed variants require variant_case_id")
        if self.variant_status in {"passed", "failed"} and self.variant_attempt_id is None:
            raise ValueError("passed or failed variants require variant_attempt_id")
        return self


class StepInput(ContractModel):
    seq: int = Field(ge=1)
    content: str = Field(min_length=1, max_length=2000)


class AttemptCreateRequest(ContractModel):
    case_id: str = Field(pattern=r"^case_[0-9]{3,}$")
    raw_input: str = Field(min_length=1, max_length=8000)
    learner_id: str | None = Field(default=None, pattern=r"^anon_[a-z0-9]+$")


class StepsRequest(ContractModel):
    steps: list[StepInput]


class CaseCreateRequest(ContractModel):
    stem: str
    reference_steps: list[str] = Field(min_length=1, max_length=30)
    title: str | None = None
    subject: Literal[
        "calculus", "linear_algebra", "probability", "other"
    ] = "other"
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    tags: list[str] | None = None

    @field_validator("stem")
    @classmethod
    def clean_stem(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("题干不能为空")
        if len(cleaned) > 4000:
            raise ValueError("题干不能超过 4000 个字符")
        return cleaned

    @field_validator("reference_steps")
    @classmethod
    def clean_reference_steps(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for index, step in enumerate(value, start=1):
            content = step.strip()
            if not content:
                raise ValueError(f"参考步骤第 {index} 行为空")
            if len(content) > 2000:
                raise ValueError(f"参考步骤第 {index} 行超过 2000 个字符")
            cleaned.append(content)
        return cleaned

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("标题不能为空")
        if len(cleaned) > 120:
            raise ValueError("标题不能超过 120 个字符")
        return cleaned

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return []
        cleaned = [tag.strip() for tag in value]
        for tag in cleaned:
            if not tag:
                raise ValueError("标签不能为空")
            if len(tag) > 40:
                raise ValueError("单个标签不能超过 40 个字符")
        if len(cleaned) != len(set(cleaned)):
            raise ValueError("标签不能重复")
        return cleaned
