from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class L0Filters:
    extensions: list[str] | None = None
    modified_after: str | None = None
    modified_before: str | None = None
    min_size: int | None = None
    max_size: int | None = None


@dataclass
class QueryPlan:
    intent: str
    l0_filters: L0Filters | None
    l1_query_text: str
    l1_threshold: float
    requires_l2: bool
    l2_skills: list[str]
    l2_top_k: int
    privacy_mode: str
    raw_user_text: str
    planner_model_id: str


@dataclass
class SearchHit:
    path: str
    score: float
    tier: str
    layers: list[str] = field(default_factory=list)
    excerpt: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    reasoning: str = ""


@dataclass
class ResponseStats:
    pipeline: str
    latency_ms: float
    l0_candidates: int
    l1_candidates: int
    l2_files_parsed: int
    index_size_mb: float
    index_dram_estimate_mb: float


@dataclass
class AskResponse:
    query_plan: QueryPlan
    hits: list[SearchHit]
    answer_summary: str
    warnings: list[str]
    stats: ResponseStats
