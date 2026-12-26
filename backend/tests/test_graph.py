import json

from langgraph.types import Command

from app.agents.graph import build_graph

HIT = {"filename": "db.md", "page": None, "score": 0.5, "text": "pool exhausted, check or restart"}


def fake_llm(risky=False, source=1, calls=None):
    def llm(agent: str, prompt: str) -> str:
        if calls is not None:
            calls.append(agent)
        return json.dumps({
            "classify": {"category": "database", "severity": "high", "services": ["api"]},
            "analyze": {"causes": [{"cause": "pool", "reasoning": "runbook", "sources": [source]}]},
            "recommend": {"steps": [{"action": "check", "expected": "count", "risky": risky, "sources": [source]}]},
            "verify": {"unsupported": []},
        }[agent])
    return llm


def run(llm, hits=(HIT,)):
    graph = build_graph(llm, lambda query, limit: list(hits))
    config = {"configurable": {"thread_id": "t"}}
    return graph, config, graph.invoke({"incident": "API 500"}, config)


def test_verified_report_cites_sources() -> None:
    result = run(fake_llm())[2]
    assert result["report"]["status"] == "source_matched"
    assert result["report"]["sources"][0]["filename"] == "db.md"


def test_risky_step_waits_for_human() -> None:
    graph, config, result = run(fake_llm(risky=True))
    assert "__interrupt__" in result and "approved" not in result
    assert graph.invoke(Command(resume=False), config)["approved"] is False


def test_no_context_skips_analysis() -> None:
    calls: list[str] = []
    result = run(fake_llm(calls=calls), hits=())[2]
    assert result["report"]["status"] == "insufficient_evidence" and calls == ["classify"]


def test_wrong_citation_is_corrected() -> None:
    result = run(fake_llm(source=9))[2]
    assert result["report"]["causes"][0]["sources"] == [1]


def test_unsupported_claim_retries_then_gives_up() -> None:
    calls: list[str] = []
    other = {**HIT, "text": "disk is full"}
    result = run(fake_llm(calls=calls), hits=(other,))[2]
    assert result["report"]["status"] == "insufficient_evidence" and calls.count("verify") == 3


def test_invalid_llm_output_is_retried() -> None:
    good, replies = fake_llm(), iter(["not json"])
    result = run(lambda a, p: next(replies, None) or good(a, p))[2]
    assert result["report"]["status"] == "source_matched"


def test_model_objection_is_shown_as_warning() -> None:
    good = fake_llm()
    result = run(lambda a, p: '{"unsupported": ["pool"]}' if a == "verify" else good(a, p))[2]
    assert result["report"]["model_warnings"] == ["pool"]
