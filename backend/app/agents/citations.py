"""Choose citations by wording, because small models often cite the wrong source."""
import re

STOP = {"check", "verify", "review", "the", "and", "for", "with", "not", "are", "need", "approval"}


def terms(text: str) -> set[str]:
    words = re.findall(r"[a-z]{3,}", text.lower())
    kept = [w for w in words if w not in STOP] or words
    return {w[:5] for w in kept}  # crude stemming: restart and restarting match


def match(claim: str, context: list[dict], threshold: float = 0.5) -> list[int]:
    wanted = terms(claim)
    if not wanted or not context:
        return []
    words = {c["id"]: {w[:5] for w in re.findall(r"[a-z]{3,}", c["text"].lower())} for c in context}
    scores = {i: len(wanted & found) / len(wanted) for i, found in words.items()}
    best = max(scores.values())
    return [i for i, score in scores.items() if score == best] if best >= threshold else []
