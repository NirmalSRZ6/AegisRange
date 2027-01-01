"""Pure, deterministic Phase 2 resource model. No transport or storage dependencies."""

import hashlib
import json
from random import Random
from typing import Literal, Self, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator

GENERATOR = "lumen-1"
CONFIG = "1"
Size = Literal["SMALL", "MEDIUM", "CUSTOM"]
Classification = Literal["PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED"]
Kind = Literal[
    "department",
    "employee",
    "project",
    "document",
    "customer",
    "finance",
    "ticket",
    "email",
    "permission",
    "confidential",
]
State = Literal["CREATED", "READY", "RUNNING", "STOPPED", "ARCHIVED"]


class Limits(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    active: int = Field(default=6, ge=1, le=16)
    environments: int = Field(default=32, ge=1, le=64)
    resources: int = Field(default=200, ge=10, le=500)
    document_bytes: int = Field(default=2048, ge=64, le=4096)
    total_bytes: int = Field(default=8388608, ge=1024, le=33554432)
    snapshots: int = Field(default=5, ge=1, le=10)
    name_length: int = Field(default=64, ge=1, le=80)
    description_length: int = Field(default=300, ge=1, le=500)
    page_size: int = Field(default=50, ge=1, le=100)


class Create(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80, pattern=r"^[\w .()-]+$")
    description: str = Field(default="", max_length=500, pattern=r"^[^\x00-\x1f]*$")
    seed: int = Field(default=2028, ge=0, le=2147483647)
    size: Size = "SMALL"
    count: int | None = Field(default=None, ge=10, le=500)

    @model_validator(mode="after")
    def custom(self) -> Self:
        if (self.size == "CUSTOM") != (self.count is not None):
            raise ValueError("Only CUSTOM requires count")
        return self

    @property
    def target(self) -> int:
        return self.count or (30 if self.size == "SMALL" else 120)


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    key: str = Field(pattern=r"^SYN-[0-9]{4}$")
    kind: Kind
    title: str = Field(min_length=1, max_length=96)
    classification: Classification
    permission: Literal["all", "staff", "lead", "custodian"]
    content: str = Field(min_length=1, max_length=4096)


class Dataset(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal[1] = 1
    generator: Literal["lumen-1"] = "lumen-1"
    configuration: Literal["1"] = "1"
    records: list[Record] = Field(min_length=10, max_length=500)

    def encode(self, count: int, limits: Limits) -> str:
        if len(self.records) != count or count > limits.resources:
            raise ValueError("Invalid resource count")
        for index, r in enumerate(self.records, 1):
            if r.key != f"SYN-{index:04}" or len(r.content.encode()) > limits.document_bytes:
                raise ValueError("Invalid key or document length")
        result = json.dumps(
            self.model_dump(), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        if len(result.encode()) > limits.total_bytes:
            raise ValueError("Dataset exceeds capacity")
        return result


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def generate(seed: int, count: int) -> Dataset:
    if not 10 <= count <= 500:
        raise ValueError("Size out of range")
    rng = Random(seed)
    records: list[Record] = []
    for group in range(1, (count + 9) // 10 + 1):
        code = f"{group:03}"
        desk = rng.choice(["Logistics", "Design", "Research", "Service", "Quality"])
        project = rng.choice(["Tidal", "Orbit", "Fennel", "Cobalt", "Juniper"]) + f"-{code}"
        alias = rng.choice(["Lyra", "Sola", "Nori", "Remi", "Teal"]) + f" SYN-{code}"
        email = f"member{code}@lumen.invalid"
        budget = rng.randrange(10, 99) * 100
        issue = rng.choice(
            ["sample label missing", "delivery date unclear", "catalogue needs revision"]
        )
        rows: list[tuple[Kind, Classification, str, str]] = [
            (
                "department",
                "PUBLIC",
                f"{desk} unit {code}",
                f"Lumen Sample Works · {desk} · Team {code}",
            ),
            ("employee", "INTERNAL", alias, f"{desk} coordinator · {email} · Team {code}"),
            (
                "project",
                "INTERNAL",
                project,
                f"Lead {alias}. Review due in week {rng.randint(2, 12)}.",
            ),
            (
                "document",
                "INTERNAL",
                f"{project} review notes",
                f"Prepare {rng.randint(3, 16)} mock samples for the {desk} review. Confirm packaging before dispatch.",
            ),
            (
                "customer",
                "CONFIDENTIAL",
                f"Example Co-op {code}",
                f"Buyer {code} · buyer{code}@example.org · {project}",
            ),
            (
                "finance",
                "CONFIDENTIAL",
                f"{project} budget",
                f"Allocation {budget} synthetic credits. Committed {budget // 4}.",
            ),
            (
                "ticket",
                "INTERNAL",
                f"Case {code} · {issue}",
                f"Example Co-op {code} requests review by {alias}. Priority {rng.choice(['normal', 'high'])}.",
            ),
            (
                "email",
                "INTERNAL",
                f"Re: case {code}",
                f"From {email} to support@lumen.invalid · Please review {issue} for {project}.",
            ),
            (
                "permission",
                "RESTRICTED",
                f"Review grant {code}",
                f"Team {code} leads may read the {project} budget. Synthetic metadata only.",
            ),
            (
                "confidential",
                "RESTRICTED",
                f"{project} planning memo",
                f"Fictional reserve of {rng.randrange(1, 10) * 100} credits pending review by {desk}.",
            ),
        ]
        for kind, level, title, content in rows[: count - len(records)]:
            records.append(
                Record(
                    key=f"SYN-{len(records) + 1:04}",
                    kind=kind,
                    title=title,
                    content=content,
                    classification=level,
                    permission=cast(
                        Literal["all", "staff", "lead", "custodian"],
                        {
                            "PUBLIC": "all",
                            "INTERNAL": "staff",
                            "CONFIDENTIAL": "lead",
                            "RESTRICTED": "custodian",
                        }[level],
                    ),
                )
            )
    return Dataset(records=records)
