from __future__ import annotations

import json
import os
import urllib.request
from urllib.parse import urlparse

from vic_aisaq_demo.schemas import L0Filters, QueryPlan


def _loopback_only(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in {"127.0.0.1", "localhost", "::1"}


def _fallback_plan(query: str, privacy_mode: str, model: str) -> QueryPlan:
    return QueryPlan(
        intent="search",
        l0_filters=L0Filters(extensions=[".pdf", ".txt", ".docx", ".md"]),
        l1_query_text=query,
        l1_threshold=0.2,
        requires_l2=True,
        l2_skills=["pdf", "docx", "txt"],
        l2_top_k=3,
        privacy_mode=privacy_mode,
        raw_user_text=query,
        planner_model_id=f"{model}-fallback",
    )


def plan_query(query: str, privacy_mode: str = "local_only") -> QueryPlan:
    base = os.environ.get("VIC_OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip()
    model = os.environ.get("VIC_OLLAMA_MODEL", "gemma4").strip()

    if privacy_mode == "local_only" and not _loopback_only(base):
        raise ValueError("privacy_mode=local_only requires loopback Ollama URL")

    prompt = {
        "role": "user",
        "content": (
            "Return strict JSON with fields: intent,l0_filters,l1_query_text,l1_threshold,"
            "requires_l2,l2_skills,l2_top_k,privacy_mode,raw_user_text,planner_model_id. "
            f"Query: {query}"
        ),
    }
    payload = {"model": model, "messages": [prompt], "stream": False, "format": "json"}
    req = urllib.request.Request(
        base.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body.get("message", {}).get("content", "{}")
        data = json.loads(content)
        filt = data.get("l0_filters") or {}
        return QueryPlan(
            intent=data.get("intent", "search"),
            l0_filters=L0Filters(
                extensions=filt.get("extensions"),
                modified_after=filt.get("modified_after"),
                modified_before=filt.get("modified_before"),
                min_size=filt.get("min_size"),
                max_size=filt.get("max_size"),
            ),
            l1_query_text=data.get("l1_query_text", query),
            l1_threshold=float(data.get("l1_threshold", 0.2)),
            requires_l2=bool(data.get("requires_l2", True)),
            l2_skills=list(data.get("l2_skills", ["pdf", "docx", "txt"])),
            l2_top_k=int(data.get("l2_top_k", 3)),
            privacy_mode=data.get("privacy_mode", privacy_mode),
            raw_user_text=data.get("raw_user_text", query),
            planner_model_id=data.get("planner_model_id", model),
        )
    except Exception:
        return _fallback_plan(query, privacy_mode=privacy_mode, model=model)
