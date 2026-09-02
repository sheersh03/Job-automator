"""Deterministic tailoring: pick the archetype summary, mirror JD keywords,
order bullets by relevance, and scaffold application answers.

The heavy rewriting (bespoke summary prose, per-question answers) is done by
Claude-in-the-loop for the MVP; this module does the reliable, mechanical part
and leaves clearly-marked stubs for the human/Claude to finish.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from .loader import split_bullets

# archetype (CLI, hyphenated) -> summary_variants key + priority bullet/skill tags
ARCHETYPES: dict[str, dict[str, Any]] = {
    "genai-agentic": {
        "summary_key": "genai_agentic",
        "tagline": "GenAI / Agentic Engineer",
        "priority_tags": ["agentic", "llm", "rag", "realtime", "latency", "reliability"],
    },
    "backend-platform": {
        "summary_key": "backend_platform",
        "tagline": "Backend / Platform Engineer",
        "priority_tags": ["backend", "scale", "kafka", "pipelines", "database", "api", "reliability"],
    },
    "founding-engineer": {
        "summary_key": "founding_engineer",
        "tagline": "Founding Engineer",
        "priority_tags": ["founding", "fullstack", "backend", "realtime", "integrations"],
    },
}

_MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _fmt_date(value: Any) -> str:
    if value is None:
        return ""
    s = str(value).strip()
    if s.lower() == "present":
        return "Present"
    m = re.match(r"^(\d{4})-(\d{1,2})$", s)
    if m:
        year, month = int(m.group(1)), int(m.group(2))
        if 1 <= month <= 12:
            return f"{_MONTHS[month]} {year}"
    m = re.match(r"^(\d{4})$", s)
    if m:
        return s
    return s


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+.#]+", (text or "").lower()))


def _skill_matches_jd(skill: str, jd_tokens: set[str]) -> bool:
    # Match if any meaningful token of the skill name appears in the JD.
    for tok in re.findall(r"[a-z0-9+.#]+", skill.lower()):
        if len(tok) >= 2 and tok in jd_tokens:
            return True
    return False


def _order_by_jd(skills: list[str], jd_tokens: set[str]) -> list[str]:
    if not jd_tokens:
        return list(skills)
    matched = [s for s in skills if _skill_matches_jd(s, jd_tokens)]
    rest = [s for s in skills if s not in matched]
    return matched + rest


def _order_bullets(bullets: list[dict], priority_tags: list[str]) -> list[str]:
    prio = set(priority_tags)

    def score(b: dict) -> int:
        return 1 if prio.intersection(set(b.get("tags", []))) else 0

    ordered = sorted(bullets, key=score, reverse=True)  # stable: keeps original order within a score
    return [b["text"] for b in ordered]


def build_model(
    cv: dict[str, Any],
    archetype: str,
    jd_text: str | None = None,
    include_unsure: bool = False,
) -> dict[str, Any]:
    if archetype not in ARCHETYPES:
        raise SystemExit(f"unknown archetype '{archetype}'. Choose one of: {', '.join(ARCHETYPES)}")
    arch = ARCHETYPES[archetype]
    jd_tokens = _tokens(jd_text) if jd_text else set()

    contact = cv.get("contact", {}) or {}
    summaries = cv.get("summary_variants", {}) or {}
    summary = (summaries.get(arch["summary_key"]) or "").strip()

    skills = cv.get("skills", {}) or {}
    core = _order_by_jd(list(skills.get("core", []) or []), jd_tokens)
    familiar = _order_by_jd(list(skills.get("familiar", []) or []), jd_tokens)

    experience = []
    excluded_unsure: list[dict] = []
    for role in cv.get("experience", []) or []:
        verified, unsure = split_bullets(role.get("bullets", []))
        chosen = list(verified)
        if include_unsure:
            chosen += unsure
        else:
            for b in unsure:
                excluded_unsure.append({"company": role.get("company", ""), "text": b["text"]})
        experience.append(
            {
                "company": role.get("company", ""),
                "title": role.get("title", ""),
                "location": role.get("location", "") or "",
                "dates": f"{_fmt_date(role.get('start'))} - {_fmt_date(role.get('end'))}".strip(" -"),
                "bullets": _order_bullets(chosen, arch["priority_tags"]),
                "stack": role.get("stack", []) or [],
            }
        )

    projects = [
        {
            "name": p.get("name", ""),
            "org": p.get("org", "") or "",
            "url": p.get("url", "") or "",
            "desc": p.get("desc", "") or "",
        }
        for p in (cv.get("projects", []) or [])
    ]

    education = [
        {
            "degree": e.get("degree", ""),
            "school": e.get("school", ""),
            "dates": _fmt_date(e.get("end")),
        }
        for e in (cv.get("education", []) or [])
    ]

    model = {
        "name": contact.get("name", ""),
        "tagline": arch["tagline"],
        "contact": {
            "email": (contact.get("email", "") or "").lower(),
            "phone": contact.get("phone", "") or "",
            "location": contact.get("location", "") or "",
            "github": contact.get("github", "") or "",
            "portfolio": contact.get("portfolio", "") or "",
            "linkedin": contact.get("linkedin", "") or "",
        },
        "summary": summary,
        "skills": {"core": core, "familiar": familiar},
        "experience": experience,
        "projects": projects,
        "education": education,
    }
    return model, excluded_unsure


def build_answers(cv: dict[str, Any], archetype: str, jd_text: str | None) -> str:
    """Scaffold application/questionnaire answers: logistics filled from facts,
    role-specific answers left as clearly-marked stubs for Claude/human to finish.
    """
    facts = cv.get("application_facts", {}) or {}
    contact = cv.get("contact", {}) or {}
    lines = [
        "# Application answers (draft — review before sending, nothing auto-sends)",
        f"_Archetype: {archetype}_",
        "",
        "## Logistics",
        f"- Total experience: {facts.get('total_experience', '<fill>')}",
        f"- Current CTC: {facts.get('current_ctc', '<fill>')}",
        f"- Expected CTC: {facts.get('expected_ctc', '<fill>')}",
        f"- Notice period: {facts.get('notice_period', '<fill>')}",
        f"- Location: {facts.get('location', '<fill>')}",
        f"- GitHub: {contact.get('github', '<fill>')}",
        f"- Portfolio: {contact.get('portfolio', '<fill>')}",
        "",
        "## Role-specific (Claude-in-the-loop to draft from the JD)",
        "- Why this role / company: <STUB — tailor to the JD>",
        "- Most relevant experience: <STUB — pull the 1-2 strongest matching bullets>",
        "- Any screening questions: <STUB>",
    ]
    if not jd_text:
        lines.append("")
        lines.append("> No JD provided, so role-specific answers are pure stubs.")
    return "\n".join(lines) + "\n"
