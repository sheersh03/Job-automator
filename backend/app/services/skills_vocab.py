"""Curated tech-skill vocabulary for JD gap analysis.

extract_required(jd)   -> skills the JD asks for (vocab terms present in it)
cv_coverage(master_cv) -> skills the CV covers (vocab terms in skills/stack)

Deterministic, no API key. Catches named tools/skills, not semantic phrasing.
"""
from __future__ import annotations

import re
from typing import Any

# Display forms; matching is case-insensitive.
VOCAB = [
    # languages
    "Python", "Java", "JavaScript", "TypeScript", "Golang", "Rust", "C++", "C#",
    "Kotlin", "Scala", "Ruby", "PHP", "Swift", "SQL",
    # backend frameworks
    "FastAPI", "Flask", "Django", "Spring Boot", "Spring", "Node.js", "Express",
    "NestJS", "Rails", ".NET",
    # frontend
    "React", "Angular", "Vue", "Next.js", "Svelte", "React Native", "Tailwind",
    # cloud / infra / devops
    "AWS", "GCP", "Azure", "Kubernetes", "Docker", "Terraform", "Ansible",
    "Jenkins", "GitHub Actions", "CI/CD", "Serverless", "Lambda", "Nginx",
    # data
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Kafka", "RabbitMQ", "Spark",
    "Airflow", "Snowflake", "Elasticsearch", "DynamoDB", "BigQuery", "PgBouncer",
    # ai / ml / llm
    "LLM", "RAG", "LangChain", "LangGraph", "Vector Database", "Pinecone",
    "Qdrant", "Weaviate", "Embeddings", "OpenAI", "Hugging Face", "PyTorch",
    "TensorFlow", "Machine Learning", "Deep Learning", "NLP", "MLOps",
    "Fine-tuning", "Prompt Engineering", "Agentic", "Transformers", "MCP",
    # architecture / practices
    "Microservices", "REST", "GraphQL", "gRPC", "WebSockets", "Event-Driven",
    "Distributed Systems", "TDD", "Agile", "gRPC", "Observability", "Prometheus",
    "Grafana",
]


def _present(term: str, text: str) -> bool:
    t = term.lower()
    if " " in t or any(ch in t for ch in "+#./"):
        return t in text  # substring for C++, C#, Node.js, CI/CD, "machine learning"
    return re.search(r"\b" + re.escape(t) + r"\b", text) is not None


def extract_required(jd_text: str) -> list[str]:
    text = (jd_text or "").lower()
    seen, out = set(), []
    for term in VOCAB:
        if term.lower() in seen:
            continue
        if _present(term, text):
            out.append(term)
            seen.add(term.lower())
    return out


def cv_coverage(cv: dict[str, Any]) -> set[str]:
    skills = cv.get("skills", {}) or {}
    parts = list(skills.get("core", []) or []) + list(skills.get("familiar", []) or [])
    for role in cv.get("experience", []) or []:
        parts += role.get("stack", []) or []
    parts += cv.get("skills", {}).get("domains", []) or []
    text = " ".join(str(p) for p in parts).lower()
    return {term for term in VOCAB if _present(term, text)}
