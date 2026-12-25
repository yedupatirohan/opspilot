from typing import Literal

from pydantic import BaseModel, Field


class Classification(BaseModel):
    category: str
    severity: Literal["low", "medium", "high", "critical"]
    services: list[str]


class Cause(BaseModel):
    cause: str
    reasoning: str
    sources: list[int]


class Analysis(BaseModel):
    causes: list[Cause] = Field(min_length=1)


class Step(BaseModel):
    action: str
    expected: str
    risky: bool
    sources: list[int]


class Plan(BaseModel):
    steps: list[Step] = Field(min_length=1)


class Verdict(BaseModel):
    unsupported: list[str]
