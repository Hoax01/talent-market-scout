from typing import Any, Literal, TypedDict
from pydantic import BaseModel, Field


class Request(BaseModel):
    role: str = ''
    location: str = ''
    country: Literal['gb', 'us', 'in', 'au', 'ca'] = 'gb'
    details: str = ''


class Intake(BaseModel):
    request: Request
    questions: list[str] = Field(default_factory=list, max_length=3)


class Plan(BaseModel):
    titles: list[str] = Field(min_length=1, max_length=3)
    location: str
    days: int = Field(default=30, ge=1, le=180)
    target: int = Field(default=50, ge=1, le=300)


class Posting(BaseModel):
    id: str
    title: str
    employer: str
    location: str
    description: str
    url: str
    created: str
    salary_min: float | None = None
    salary_max: float | None = None
    currency: str
    period: str = 'annual'
    predicted: bool = False


class SkillEvidence(BaseModel):
    posting_id: str
    skills: list[str]


class Batch(BaseModel):
    evidence: list[SkillEvidence]


class Relevance(BaseModel):
    relevant_ids: list[str]


class Insight(BaseModel):
    finding: str
    confidence: Literal['High', 'Medium', 'Low']
    postings: int
    evidence_ids: list[str]


class Recommendations(BaseModel):
    title: str
    salary_band: str
    skills: list[str]


class Brief(BaseModel):
    summary: str
    insights: list[Insight]
    recommendations: Recommendations
    hiring_outlook: Literal['Favourable', 'Competitive', 'Hard to fill']
    outlook_reason: str
    run_notes: list[str]


class RequestData(TypedDict):
    role: str
    location: str
    country: Literal['gb', 'us', 'in', 'au', 'ca']
    details: str


class PlanData(TypedDict):
    titles: list[str]
    location: str
    days: int
    target: int


class PostingData(TypedDict):
    id: str
    title: str
    employer: str
    location: str
    description: str
    url: str
    created: str
    salary_min: float | None
    salary_max: float | None
    currency: str
    period: str
    predicted: bool


class State(TypedDict, total=False):
    raw: str
    request: RequestData
    questions: list[str]
    answers: list[dict[str, Any]]
    clarification_rounds: int
    plan: PlanData
    postings: list[PostingData]
    attempts: int
    notes: list[str]
    metrics: dict[str, Any]
    brief: dict[str, Any]
