"""Relevance matcher: score a job against Sheersh's master CV and pick the
best-fit archetype. Deterministic keyword overlap (no API key needed).

Replaces the toy ai_matcher. Used to decide which fresh jobs are worth
surfacing + auto-generating a tailored CV for.
"""
from __future__ import annotations

import re
from typing import Any

from app.services.cv.tailor import ARCHETYPES


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+.#]+", (text or "").lower()))


def _matched_skills(skills: list[str], tokens: set[str]) -> list[str]:
    """Return the skill names whose tokens appear in the JD (the evidence)."""
    out = []
    for skill in skills or []:
        for tok in re.findall(r"[a-z0-9+.#]+", skill.lower()):
            if len(tok) >= 2 and tok in tokens:
                out.append(skill)
                break
    return out


# A job must read like an engineering/software/AI role or it isn't a fit,
# regardless of stray keyword overlap in the description.
_ROLE_GATE = [
    "engineer", "developer", "sde", "programmer", "software",
    "backend", "back-end", "full stack", "fullstack", "full-stack",
    "machine learning", "ml engineer", "devops", "data engineer",
    "platform", "architect",
]
# Obvious non-fits that sometimes carry "AI"/"search"/"engineer" tokens.
_ROLE_DENY = [
    "translation", "translator", "validator", "annotation", "annotator",
    "recruiter", "sales", "paid search", "seo", "content writer",
]


def _passes_role_gate(title: str) -> bool:
    t = title.lower()
    if any(bad in t for bad in _ROLE_DENY):
        return False
    return any(good in t for good in _ROLE_GATE)


def match(title: str, description: str, cv: dict[str, Any]) -> tuple[int, str, list[str]]:
    """Return (score, best_archetype, matched_terms).

    score = 2*core-skill hits + 1*familiar hits + best archetype tag hits.
    matched_terms = the exact CV keywords found in the JD (the evidence behind
    the score). Jobs whose TITLE is not an eng/software/AI role score 0.
    """
    tokens = _tokens(f"{title} {description}")
    if not _passes_role_gate(title):
        return 0, "backend-platform", []
    skills = cv.get("skills", {}) or {}
    core_m = _matched_skills(skills.get("core", []), tokens)
    fam_m = _matched_skills(skills.get("familiar", []), tokens)

    best_arch = "backend-platform"
    best_arch_score = -1
    best_tags: list[str] = []
    for name, cfg in ARCHETYPES.items():
        tag_hits = [tag for tag in cfg["priority_tags"] if tag in tokens]
        if len(tag_hits) > best_arch_score:
            best_arch_score = len(tag_hits)
            best_arch = name
            best_tags = tag_hits

    score = len(core_m) * 2 + len(fam_m) + max(best_arch_score, 0)
    # matched_terms = ONLY real CV skills found in the JD. Archetype tags
    # (e.g. "scale", "backend") feed the score but are NOT CV skills, so they
    # must not be shown as "your CV keywords".
    matched_terms = core_m + fam_m
    return score, best_arch, matched_terms
